"""
Estadísticas, backtest y generación de jugadas para Baloto.

Baloto: 5 balotas del 1 al 43 + superbalota del 1 al 16.

Uso:
    python prediccion.py                      # estadísticas + backtest + 10 jugadas
    python prediccion.py --jugadas 20 --estrategia reciente
    python prediccion.py --sin-backtest

Estrategias (todas usan SOLO los sorteos anteriores al que se evalúa):
    azar        todos los números con el mismo peso (línea base)
    frecuencia  peso proporcional a cuántas veces ha salido cada número
    reciente    como frecuencia, pero los sorteos recientes pesan más
    atrasados   más peso a los números que llevan más sorteos sin salir
    calientes_frios  la estrategia original: 3 de los más salidos + 3 de los menos salidos
"""

import argparse
import os

import numpy as np
import pandas as pd

ARCHIVO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "baloto.csv")
N_BOLAS, N_SB = 43, 16
BOLAS = ["b1", "b2", "b3", "b4", "b5"]


# ---------------------------------------------------------------- datos
def cargar():
    df = pd.read_csv(ARCHIVO).sort_values("sorteo").reset_index(drop=True)
    assert df[BOLAS].min().min() >= 1 and df[BOLAS].max().max() <= N_BOLAS, "balota fuera de rango"
    assert df["sb"].between(1, N_SB).all(), "superbalota fuera de rango"
    return df


def matriz(df):
    """Matriz (sorteos x 43) con 1 si el número salió en ese sorteo."""
    m = np.zeros((len(df), N_BOLAS), dtype=np.int8)
    for i, fila in enumerate(df[BOLAS].values):
        m[i, fila - 1] = 1
    sb = np.zeros((len(df), N_SB), dtype=np.int8)
    sb[np.arange(len(df)), df["sb"].values - 1] = 1
    return m, sb


# ---------------------------------------------------------------- estrategias
# cada estrategia recibe la matriz de sorteos pasados y devuelve pesos (no tienen que sumar 1)
def w_azar(m):
    return np.ones(m.shape[1])


def w_frecuencia(m):
    return m.sum(axis=0) + 1.0  # +1 para que ningún número quede en cero


def w_reciente(m, vida_media=30):
    edad = np.arange(len(m))[::-1]  # 0 = último sorteo
    decaimiento = 0.5 ** (edad / vida_media)
    return (m * decaimiento[:, None]).sum(axis=0) + 0.5


def w_atrasados(m):
    n = len(m)
    atraso = np.full(m.shape[1], n, dtype=float)
    for j in range(m.shape[1]):
        idx = np.flatnonzero(m[:, j])
        if len(idx):
            atraso[j] = n - 1 - idx[-1]
    return atraso + 1.0


ESTRATEGIAS = {
    "azar": w_azar,
    "frecuencia": w_frecuencia,
    "reciente": w_reciente,
    "atrasados": w_atrasados,
    "calientes_frios": None,  # caso especial, ver generar()
}


# ---------------------------------------------------------------- generación
def _muestra(pesos, k, rng):
    p = pesos / pesos.sum()
    return np.sort(rng.choice(len(p), size=k, replace=False, p=p) + 1)


def _calientes_frios(m, rng, n_grupo=6):
    orden = np.argsort(-(m.sum(axis=0)) + rng.random(m.shape[1]) * 1e-3)  # desempate aleatorio
    calientes, frios = orden[:n_grupo] + 1, orden[-n_grupo:] + 1
    return np.sort(np.concatenate([rng.choice(calientes, 3, replace=False),
                                   rng.choice(frios, 2, replace=False)]))


def generar(estrategia, m, msb, rng):
    """Una jugada (5 balotas, superbalota) usando solo el historial m / msb."""
    if estrategia == "calientes_frios":
        bolas = _calientes_frios(m, rng)
        sb = int(np.argmax(msb.sum(axis=0) + rng.random(N_SB) * 1e-3)) + 1
        return bolas, sb
    f = ESTRATEGIAS[estrategia]
    return _muestra(f(m), 5, rng), int(_muestra(f(msb), 1, rng)[0])


def es_jugada_tipica(bolas, rango_suma):
    """Filtros de 'forma'. NO aumentan la probabilidad de ganar (todas las
    combinaciones son igual de probables); solo evitan combinaciones raras
    o muy jugadas por otras personas (menos riesgo de compartir el premio)."""
    pares = int((bolas % 2 == 0).sum())
    consecutivos = int((np.diff(bolas) == 1).sum())
    altos = int((bolas > 31).sum())  # >31: fuera de "fechas de cumpleaños"
    return (rango_suma[0] <= bolas.sum() <= rango_suma[1]
            and 1 <= pares <= 4
            and consecutivos <= 1
            and altos >= 1)


def jugadas(df, estrategia, n, rng):
    m, msb = matriz(df)
    sumas = df[BOLAS].sum(axis=1)
    rango = (int(round(sumas.quantile(0.15))), int(round(sumas.quantile(0.85))))
    vistas, salida = set(), []
    while len(salida) < n:
        bolas, sb = generar(estrategia, m, msb, rng)
        clave = (tuple(bolas), sb)
        if clave not in vistas and es_jugada_tipica(bolas, rango):
            vistas.add(clave)
            salida.append((bolas, sb))
    return salida, rango


# ---------------------------------------------------------------- estadísticas
def estadisticas(df):
    m, msb = matriz(df)
    n = len(df)
    print(f"\n=== Histórico: {n} sorteos ({df['sorteo'].min()} – {df['sorteo'].max()}"
          f"{', último: ' + str(df['fecha'].dropna().iloc[-1]) if df['fecha'].notna().any() else ''})")

    cnt = pd.Series(m.sum(axis=0), index=range(1, N_BOLAS + 1))
    esperado = n * 5 / N_BOLAS
    chi2 = ((cnt - esperado) ** 2 / esperado).sum()
    print(f"\nBalotas: cada número debería salir ~{esperado:.1f} veces.")
    print("  Más salidos :", ", ".join(f"{k}({v})" for k, v in cnt.sort_values(ascending=False).head(8).items()))
    print("  Menos salidos:", ", ".join(f"{k}({v})" for k, v in cnt.sort_values().head(8).items()))
    print(f"  Chi² de uniformidad = {chi2:.1f} con 42 g.l. (valor típico si es puro azar: 42 ± 9;"
          f" >61 sería sospechoso)")

    cnt_sb = pd.Series(msb.sum(axis=0), index=range(1, N_SB + 1))
    esp_sb = n / N_SB
    chi2_sb = ((cnt_sb - esp_sb) ** 2 / esp_sb).sum()
    print(f"\nSuperbalota: cada número debería salir ~{esp_sb:.1f} veces.")
    print("  Conteos:", ", ".join(f"{k}({v})" for k, v in cnt_sb.items()))
    print(f"  Chi² = {chi2_sb:.1f} con 15 g.l. (típico: 15 ± 5.5; >25 sería sospechoso)")

    sumas = df[BOLAS].sum(axis=1)
    print(f"\nSuma de las 5 balotas: media {sumas.mean():.0f}, 70% central entre "
          f"{sumas.quantile(.15):.0f} y {sumas.quantile(.85):.0f} (teórico con azar: 110)")


# ---------------------------------------------------------------- backtest
def backtest(df, minimo=100, tickets=100, seed=0):
    """Para cada sorteo desde `minimo`, genera `tickets` jugadas con cada estrategia
    usando solo los sorteos anteriores, y cuenta aciertos contra el resultado real."""
    rng = np.random.default_rng(seed)
    m, msb = matriz(df)
    n_eval = len(df) - minimo
    print(f"\n=== Backtest: {n_eval} sorteos evaluados, {tickets} jugadas por sorteo y estrategia")
    print("  (con azar se esperan 0.581 aciertos de balotas por jugada y 6.25% de superbalota)\n")
    print(f"  {'estrategia':<16}{'aciertos/jugada':>16}{'vs azar':>10}{'z':>7}{'superbalota':>13}{'3+ aciertos':>13}")

    esperado = 5 * 5 / N_BOLAS
    resultados = {}
    for nombre in ESTRATEGIAS:
        por_sorteo, sb_hits, tres = [], 0, 0
        for i in range(minimo, len(df)):
            reales, sb_real = m[i].astype(bool), df["sb"].iat[i]
            hits = []
            for _ in range(tickets):
                bolas, sb = generar(nombre, m[:i], msb[:i], rng)
                h = int(reales[bolas - 1].sum())
                hits.append(h)
                tres += h >= 3
                sb_hits += sb == sb_real
            por_sorteo.append(np.mean(hits))
        por_sorteo = np.array(por_sorteo)
        media = por_sorteo.mean()
        # error estándar entre sorteos (las jugadas de un mismo sorteo están correlacionadas)
        z = (media - esperado) / (por_sorteo.std(ddof=1) / np.sqrt(len(por_sorteo)))
        total = n_eval * tickets
        resultados[nombre] = media
        print(f"  {nombre:<16}{media:>16.3f}{(media / esperado - 1) * 100:>+9.1f}%{z:>7.2f}"
              f"{sb_hits / total * 100:>12.2f}%{tres / total * 100:>12.2f}%")
    print("\n  |z| < 2 significa que la diferencia con el azar es ruido estadístico.")
    return resultados


# ---------------------------------------------------------------- main
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--estrategia", choices=list(ESTRATEGIAS), default="azar")
    parser.add_argument("--jugadas", type=int, default=10)
    parser.add_argument("--sin-backtest", action="store_true")
    parser.add_argument("--seed", type=int, default=None)
    args = parser.parse_args()

    df = cargar()
    estadisticas(df)
    if not args.sin_backtest:
        backtest(df)

    rng = np.random.default_rng(args.seed)
    salida, rango = jugadas(df, args.estrategia, args.jugadas, rng)
    print(f"\n=== {args.jugadas} jugadas (estrategia: {args.estrategia}; suma entre {rango[0]} y {rango[1]},"
          f" mezcla de pares/impares, sin muchos consecutivos)")
    for bolas, sb in salida:
        print(f"  {' - '.join(f'{b:02d}' for b in bolas)}   SB {sb:02d}   (suma {bolas.sum()})")
    print("\nRecuerde: cada combinación tiene la misma probabilidad (1 en 15.401.568 para el premio mayor).")


if __name__ == "__main__":
    main()
