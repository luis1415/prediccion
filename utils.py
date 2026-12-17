"""Funciones de apoyo para el dashboard (baloto.py). Los datos vienen de data/baloto.csv,
que se actualiza con `python actualizar_historico.py`. La generación de jugadas está en prediccion.py."""

import pandas as pd

from prediccion import BOLAS, N_BOLAS, N_SB, cargar


def df_num_conteo():
    """Conteo de las 5 balotas (1-43). La superbalota se cuenta aparte porque es otro bombo."""
    df = cargar()
    conteo = df[BOLAS].stack().value_counts().reindex(range(1, N_BOLAS + 1), fill_value=0)
    return pd.DataFrame({"numero": conteo.index, "conteo": conteo.values})


def df_sb_conteo():
    """Conteo de la superbalota (1-16)."""
    conteo = cargar()["sb"].value_counts().reindex(range(1, N_SB + 1), fill_value=0)
    return pd.DataFrame({"numero": conteo.index, "conteo": conteo.values})
