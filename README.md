# Baloto: estadísticas y generador de jugadas

Descarga el histórico de resultados de Baloto (Colombia), muestra estadísticas, compara estrategias contra el azar y genera jugadas. Cada jugada tiene 5 balotas del 1 al 43 y una superbalota del 1 al 16.

> **Este programa no predice resultados.** Todas las combinaciones tienen la misma probabilidad de ganar el premio mayor: 1 en 15.401.568.

## Instalación

Probado con Python 3.9.

```bash
python3 -m venv venv
source venv/bin/activate
pip install numpy==1.25.0 pandas==2.0.3 requests==2.31.0 beautifulsoup4==4.12.2 dash==2.11.1 plotly==5.15.0
```

## Uso

### Generar jugadas

```bash
python prediccion.py                  # estadísticas + backtest + 10 jugadas
python prediccion.py --sin-backtest   # omite el backtest (más rápido)
python prediccion.py --jugadas 20 --estrategia reciente
```

| Opción | Descripción | Por defecto |
|---|---|---|
| `--jugadas N` | Cantidad de jugadas | `10` |
| `--estrategia` | Estrategia para elegir los números | `azar` |
| `--sin-backtest` | No ejecuta el backtest | desactivada |
| `--seed N` | Semilla, para repetir las mismas jugadas | aleatoria |

Estrategias disponibles:

| Estrategia | Cómo elige |
|---|---|
| `azar` | Todos los números tienen el mismo peso |
| `frecuencia` | Más peso a los números que más han salido |
| `reciente` | Como `frecuencia`, pero los sorteos recientes pesan más |
| `atrasados` | Más peso a los números que llevan más sorteos sin salir |
| `calientes_frios` | 3 de los números más salidos y 2 de los menos salidos |

Con cualquier estrategia se descartan las combinaciones poco típicas (por ejemplo, todas pares o con varios consecutivos). Este filtro no aumenta la probabilidad de ganar.

El backtest prueba cada estrategia con los sorteos pasados, usando solo los datos anteriores a cada sorteo. Si `|z| < 2`, la diferencia con el azar es ruido estadístico.

### Actualizar el histórico

```bash
python actualizar_historico.py
```

Descarga de [baloto.com](https://baloto.com) solo los sorteos que faltan. Si se interrumpe, al ejecutarlo otra vez continúa con los faltantes. Opciones: `--hasta N` (último sorteo a descargar) y `--pausa S` (segundos mínimos entre peticiones).

### Ver las gráficas

```bash
python baloto.py
```

Abre <http://127.0.0.1:8050> en el navegador para ver cuántas veces ha salido cada número.

## Archivos

| Archivo | Contenido |
|---|---|
| `prediccion.py` | Estadísticas, backtest y generación de jugadas |
| `actualizar_historico.py` | Descarga incremental de resultados |
| `baloto.py` | Gráficas en el navegador (Dash) |
| `utils.py` | Conteos que usa `baloto.py` |
| `data/baloto.csv` | Histórico en uso, desde el sorteo 2081 |
| `baloto_scrapping_*.py`, `historico_baloto*.csv` | Versión anterior de la descarga y sus datos |

`historico_baloto_actualizado.csv` se usa para reconstruir `data/baloto.csv` si este no existe.
