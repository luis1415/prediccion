from bs4 import BeautifulSoup
import requests
import pandas as pd
from random import randint
import time


inicio = 2081
final = 2355

sorteo = inicio

data = {"balotas": [], "sb": [], "sorteo": []}

while sorteo <= final:
    url = f"https://baloto.com/resultados-baloto/{sorteo}"

    page = requests.get(url)
    bs4_object = BeautifulSoup(page.text, "html.parser")

    balotas = bs4_object.find_all("div", class_="yellow-ball")
    super_balota = bs4_object.find("div", class_="red-ball")

    data["balotas"].append([i.text.strip() for i in balotas])
    data["sb"].append(super_balota.text.strip())

    data["sorteo"].append(sorteo)

    sorteo += 1
    time.sleep(randint(1, 5))

df = pd.DataFrame(data)
df.to_csv("historico_baloto.csv")
