"""
Actualiza el histórico de Baloto de forma incremental.

- Lee data/baloto.csv (si no existe, lo crea a partir de historico_baloto_actualizado.csv).
- Detecta el último sorteo publicado en baloto.com.
- Descarga solo los sorteos que faltan y guarda cada pocos sorteos
  (si se interrumpe, se vuelve a correr y sigue donde quedó).

Uso:
    python actualizar_historico.py            # hasta el último sorteo publicado
    python actualizar_historico.py --hasta 2500
"""

import argparse
import ast
import os
import re
import time
from datetime import date
from random import uniform

import pandas as pd
import requests
from bs4 import BeautifulSoup

BASE_URL = "https://baloto.com"
ARCHIVO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "baloto.csv")
ARCHIVO_VIEJO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "historico_baloto_actualizado.csv")
COLUMNAS = ["sorteo", "fecha", "b1", "b2", "b3", "b4", "b5", "sb"]
HEADERS = {"User-Agent": "Mozilla/5.0 (baloto-historico)"}

MESES = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
    "julio": 7, "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10,
    "noviembre": 11, "diciembre": 12,
}


def migrar_csv_viejo():
    """Convierte el CSV viejo (balotas como texto de lista) al formato nuevo."""
    df = pd.read_csv(ARCHIVO_VIEJO)
    filas = []
    for _, r in df.iterrows():
        bolas = sorted(int(x) for x in ast.literal_eval(r["balotas"]))
        filas.append([int(r["sorteo"]), None, *bolas, int(r["sb"])])
    nuevo = pd.DataFrame(filas, columns=COLUMNAS)
    return nuevo.drop_duplicates("sorteo").sort_values("sorteo").reset_index(drop=True)


def cargar_historico():
    if os.path.exists(ARCHIVO):
        return pd.read_csv(ARCHIVO)
    if os.path.exists(ARCHIVO_VIEJO):
        print(f"Migrando {os.path.basename(ARCHIVO_VIEJO)} -> data/baloto.csv")
        return migrar_csv_viejo()
    return pd.DataFrame(columns=COLUMNAS)


def guardar(df):
    os.makedirs(os.path.dirname(ARCHIVO), exist_ok=True)
    df = df.drop_duplicates("sorteo", keep="last").sort_values("sorteo")
    df.to_csv(ARCHIVO, index=False)


def ultimo_sorteo_publicado(session):
    page = session.get(f"{BASE_URL}/resultados", timeout=30)
    page.raise_for_status()
    numeros = [int(n) for n in re.findall(r"resultados-baloto/(\d+)", page.text)]
    if not numeros:
        raise RuntimeError("No se encontró el último sorteo en baloto.com/resultados")
    return max(numeros)


def parsear_fecha(texto):
    m = re.search(r"(\d{1,2}) de ([A-Za-zÁÉÍÓÚáéíóú]+) de (\d{4})", texto)
    if not m:
        return None
    mes = MESES.get(m.group(2).lower())
    if not mes:
        return None
    return date(int(m.group(3)), mes, int(m.group(1))).isoformat()


def descargar_sorteo(session, sorteo, reintentos=3):
    url = f"{BASE_URL}/resultados-baloto/{sorteo}"
    for intento in range(reintentos):
        try:
            page = session.get(url, timeout=30)
            page.raise_for_status()
            soup = BeautifulSoup(page.text, "html.parser")
            bolas = [int(d.text.strip()) for d in soup.find_all("div", class_="yellow-ball")]
            sb = soup.find("div", class_="red-ball")
            if len(bolas) != 5 or sb is None:
                print(f"  sorteo {sorteo}: formato inesperado, se omite")
                return None
            # la fecha aparece justo después de "SORTEO 2.745"
            texto = soup.get_text(" ", strip=True)
            idx = texto.find("SORTEO")
            fecha = parsear_fecha(texto[idx: idx + 80]) if idx >= 0 else None
            return [sorteo, fecha, *sorted(bolas), int(sb.text.strip())]
        except (requests.RequestException, ValueError) as e:
            espera = 5 * (intento + 1)
            print(f"  sorteo {sorteo}: error ({e}), reintento en {espera}s")
            time.sleep(espera)
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--hasta", type=int, help="último sorteo a descargar")
    parser.add_argument("--pausa", type=float, default=1.0, help="segundos mínimos entre peticiones")
    args = parser.parse_args()

    session = requests.Session()
    session.headers.update(HEADERS)

    df = cargar_historico()
    hasta = args.hasta or ultimo_sorteo_publicado(session)
    desde = int(df["sorteo"].min()) if len(df) else hasta
    existentes = set(df["sorteo"].astype(int))
    faltantes = [s for s in range(desde, hasta + 1) if s not in existentes]

    print(f"Histórico: {len(df)} sorteos. Último publicado: {hasta}. Faltan: {len(faltantes)}")
    guardar(df)  # deja guardada la migración aunque falle la descarga
    if not faltantes:
        return

    nuevas = []
    for i, sorteo in enumerate(faltantes, 1):
        fila = descargar_sorteo(session, sorteo)
        if fila:
            nuevas.append(fila)
            print(f"  [{i}/{len(faltantes)}] {sorteo} {fila[1]}: {fila[2:7]} SB {fila[7]}")
        if nuevas and (i % 20 == 0 or i == len(faltantes)):
            df = pd.concat([df, pd.DataFrame(nuevas, columns=COLUMNAS)], ignore_index=True)
            guardar(df)
            nuevas = []
        time.sleep(uniform(args.pausa, args.pausa * 2))

    print(f"Listo. data/baloto.csv tiene {len(pd.read_csv(ARCHIVO))} sorteos.")


if __name__ == "__main__":
    main()
