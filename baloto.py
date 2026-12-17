import plotly.express as px
from dash import Dash, dcc, html

from prediccion import cargar
from utils import df_num_conteo, df_sb_conteo

app = Dash(__name__)

historico = cargar()
balotas = df_num_conteo()
sb = df_sb_conteo()
esperado_balotas = len(historico) * 5 / 43
esperado_sb = len(historico) / 16

fig_balotas = px.bar(balotas, x="numero", y="conteo", title="Balotas (1-43)")
fig_balotas.add_hline(y=esperado_balotas, line_dash="dash", annotation_text="esperado por azar")
fig_sb = px.bar(sb, x="numero", y="conteo", title="Superbalota (1-16)")
fig_sb.add_hline(y=esperado_sb, line_dash="dash", annotation_text="esperado por azar")

app.layout = html.Div(
    children=[
        html.H1(children="Baloto"),
        html.Div(children=f"{len(historico)} sorteos: {historico['sorteo'].min()} a {historico['sorteo'].max()}"),
        dcc.Graph(id="balotas", figure=fig_balotas),
        dcc.Graph(id="superbalota", figure=fig_sb),
    ]
)

if __name__ == "__main__":
    app.run(debug=True)
