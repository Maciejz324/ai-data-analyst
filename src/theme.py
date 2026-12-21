"""Wspólny, minimalistyczny wygląd wykresów i drobne poprawki stylu interfejsu.

Kolory wykresów pochodzą z ``.streamlit/config.toml`` (motyw Streamlit dla
Plotly). Tutaj ustawiamy tylko geometrię: cienkie słupki z zaokrąglonym
końcem, linie 2 px, punkty z obwódką w kolorze tła i stonowane osie.
"""

import plotly.graph_objects as go
import streamlit as st

SURFACE = "#ffffff"
GRID = "#efefee"
SECONDARY_INK = "#666666"

CSS = """
<style>
/* Węższa kolumna treści i więcej powietrza. */
.block-container {max-width: 1180px; padding-top: 2.5rem; padding-bottom: 4rem;}
/* Podtytuł i podpisy w drugim kolorze tekstu. */
[data-testid="stCaptionContainer"] {color: #6b6b6b;}
/* Zakładki: bez tła, cienkie podkreślenie aktywnej. */
.stTabs [data-baseweb="tab-list"] {gap: 1.25rem; border-bottom: 1px solid #ececea;}
.stTabs [data-baseweb="tab"] {padding-left: 0; padding-right: 0; background: transparent;}
/* Metryki jako spokojne kafelki. */
[data-testid="stMetric"] {border: 1px solid #ececea; border-radius: 6px; padding: 0.75rem 1rem;}
[data-testid="stMetricValue"] {font-weight: 600; font-size: 1.6rem;}
/* Wiadomości czatu bez kolorowego tła. */
[data-testid="stChatMessage"] {background: transparent; padding-left: 0;}
</style>
"""


def apply_page_style() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def style_figure(fig: go.Figure) -> go.Figure:
    """Ujednolica wygląd wykresu; nie zmienia danych ani typów śladów."""
    fig.update_layout(
        margin=dict(l=8, r=8, t=48 if fig.layout.title.text else 16, b=8),
        title=dict(font=dict(size=15), x=0, xanchor="left"),
        font=dict(color=SECONDARY_INK),
        barcornerradius=4,
        bargap=0.5,
        hoverlabel=dict(bgcolor=SURFACE, bordercolor=GRID, font=dict(color="#191919")),
        legend=dict(title=dict(text="")) if fig.layout.showlegend is not False else {},
    )
    fig.update_xaxes(showgrid=False, zeroline=False, linecolor=GRID, ticks="")
    fig.update_yaxes(gridcolor=GRID, gridwidth=1, zeroline=False, linecolor=GRID, ticks="")
    fig.update_traces(selector=dict(type="bar"), marker_line_width=0)
    fig.update_traces(selector=dict(type="histogram"), marker_line_color=SURFACE, marker_line_width=2)
    for kind in ("scatter", "scattergl"):
        fig.update_traces(selector=dict(type=kind), line_width=2,
                          marker=dict(size=8, line=dict(width=1.5, color=SURFACE)))
    return fig


def show_chart(fig: go.Figure) -> None:
    st.plotly_chart(style_figure(fig), use_container_width=True)
