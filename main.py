import requests
from bs4 import BeautifulSoup
import pandas as pd
from datetime import datetime
import re
from playwright.sync_api import sync_playwright

def extrair_dados_ate_atual(inicio_ano=2022):
    ano_atual = datetime.now().year
    todos_dados = []

    for ano in range(inicio_ano, ano_atual + 1):
        url = f"https://www.transfermarkt.com.br/ec-bahia/spielplan/verein/10010/saison_id/{ano}#BRA1"
        headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(url, headers=headers)
        soup = BeautifulSoup(response.text, "html.parser")

        tabelas = soup.find_all("div", class_="box")

        for tabela in tabelas:
            if tabela.find("div", class_="tm-tabs"):
                h2 = tabela.find("h2")
                nome_campeonato = h2.get_text(strip=True) if h2 else "Sem nome"

                table = tabela.find("table")
                if not table:
                    continue

                ths = table.find_all("th")
                colunas = [th.get_text(strip=True) for th in ths]

                for tr in table.find_all("tr"):
                    tds = tr.find_all("td")
                    tds = [td for td in tds if not td.find("img")]
                    if tds:
                        linha_dict = {"Campeonato": nome_campeonato}
                        for i, td in enumerate(tds):
                            link = td.find('a', title='Ficha de jogo')
                            if i < len(colunas):
                                linha_dict[colunas[i]] = td.get_text(strip=True)
                            else:
                                linha_dict[f"Extra_{i-len(colunas)+1}"] = td.get_text(strip=True)
                            if link:
                                url = link['href']
                                # Regex para pegar os dígitos no final da URL
                                match = re.search(r'/(\d+)$', url)
                                if match:
                                    jogo_id = match.group(1)
                                    url = "https://www.transfermarkt.com/navigation/getSubNavigation"
                                    params = {
                                        "controller": "spielbericht",
                                        "id": f"{jogo_id}"
                                    }

                                    headers = {
                                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:142.0) Gecko/20100101 Firefox/142.0",
                                        "Accept": "*/*",
                                        "Referer": f"https://www.transfermarkt.com/spielbericht/index/spielbericht/{jogo_id}",
                                        "Accept-Language": "pt-BR,pt;q=0.8,en-US;q=0.5,en;q=0.3",
                                    }

                                    resposta = requests.get(url, headers=headers, params=params)

                                    data = resposta.json()
                                    url = f"https://www.transfermarkt.com.br{data['results'][2]['link']}"  
                                    print(url)
                                    with sync_playwright() as p:
                                        browser = p.chromium.launch(headless=True)
                                        page = browser.new_page()
                                        page.goto(url)
                                        try:
                                            page.wait_for_selector("g.highcharts-data-labels.highcharts-tracker", timeout=10000)
                                            html = page.content()
                                        except:
                                            browser.close()
                                            break
                                        browser.close()                                     
                                    sopa = BeautifulSoup(html, "html.parser")
                                    teste = sopa.find_all("div",class_="large-8 columns")
                                    col = [testes.find_all("div",class_="unterueberschrift") for testes in teste]
                                    col = col[0]
                                    nomes = [div.get_text(strip=True) for div in col]
                                    tspans = sopa.find_all("tspan")
                                    valores = [t.get_text(strip=True) for t in tspans]
                                    valores.remove("%")
                                    valores = [valores[1],valores[0]]
                                    valores_outros = sopa.find_all("div",class_="sb-statistik-zahl")
                                    valores_outros = [valor_outro.get_text(strip=True) for valor_outro in valores_outros]
                                    valores = list(valores + valores_outros)
                                    nomes_completos= []
                                    for nome in nomes:
                                        nomes_completos.append(f"{nome} Casa")
                                        nomes_completos.append(f"{nome} Fora")
                                    for a,value in enumerate(valores):
                                        linha_dict[nomes_completos[a]] = value
                        todos_dados.append(linha_dict)
    return todos_dados

dados = extrair_dados_ate_atual()
df = pd.DataFrame(dados)
df.to_csv("jogos_ec_bahia2.csv", index=False, encoding="utf-8-sig")

print("CSV criado com sucesso!")
