from bs4 import BeautifulSoup
import requests
import pandas as pd
from random import randint
import time


inicio = 2355
final = 2360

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

# se lee el historico
df_historico = pd.read_csv("historico_baloto.csv")

# se le agregan los sorteos nuevos
df = pd.concat([df_historico, df], ignore_index=True)

df.to_csv("historico_baloto_actualizado.csv")
