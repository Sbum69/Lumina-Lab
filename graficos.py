"""
graficos.py — Gráficos estatísticos do Lumina Lab (Matplotlib).

Os gráficos são gerados como PNG em static/charts/ e mostrados no
dashboard com <img src="{{ url_for('static', filename='charts/...') }}">.

Legenda: [FEITO] já funciona · [TODO] falta implementar
"""

import os
import matplotlib
matplotlib.use("Agg")  # backend sem janelas: obrigatório num servidor Flask
import matplotlib.pyplot as plt

PASTA_BASE = os.path.dirname(os.path.abspath(__file__))
PASTA_CHARTS = os.path.join(PASTA_BASE, "static", "charts")

COR_PRINCIPAL = "#18181B"
COR_DESTAQUE = "#3B82F6"


def contar_por_categoria(fotos):
    """
    Devolve {categoria: quantidade}. Uma foto com 2 categorias conta nas duas.  [FEITO]
    """
    contagem = {}
    for f in fotos:
        for c in f.get("lista_categorias", []):
            contagem[c] = contagem.get(c, 0) + 1
    return contagem


def contar_por_formato(fotos):
    """Devolve {formato: quantidade}, ex.: {'JPEG': 10, 'PNG': 3}.  [TODO]"""
    # TODO
    return {}


def grafico_categorias(fotos, nome_ficheiro="categorias.png"):
    """
    FN14 — Gráfico de barras: número de fotos por categoria.  [FEITO]
    Devolve o nome do PNG gerado ou None se não houver dados.
    """
    dados = contar_por_categoria(fotos)
    if not dados:
        return None
    os.makedirs(PASTA_CHARTS, exist_ok=True)
    nomes = list(dados.keys())
    valores = list(dados.values())

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(nomes, valores, color=COR_PRINCIPAL)
    ax.set_title("Fotografias por categoria")
    ax.set_ylabel("N.º de fotos")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(PASTA_CHARTS, nome_ficheiro), dpi=120)
    plt.close(fig)  # libertar memória: importante num servidor
    return nome_ficheiro


def grafico_formatos(fotos, nome_ficheiro="formatos.png"):
    """
    FN14 — Gráfico circular (plt.pie) da distribuição por formato.  [TODO]
    Seguir o mesmo padrão de grafico_categorias, usando contar_por_formato.
    """
    # TODO
    return None
