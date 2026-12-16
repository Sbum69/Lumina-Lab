"""
graficos.py — Geração de gráficos estatísticos com Matplotlib (Passo 13 / FN14).
Matéria: M03.1 (Matplotlib), M02.3 (Dicionários), M02.5 (os).
"""

import os
import matplotlib
matplotlib.use("Agg")  # Modo sem ecrã (obrigatório para gerar gráficos num servidor Flask)
import matplotlib.pyplot as plt
import gestao_dados as dados

# Pasta onde as imagens PNG dos gráficos serão guardadas
PASTA_BASE = os.path.dirname(os.path.abspath(__file__))
PASTA_CHARTS = os.path.join(PASTA_BASE, "static", "charts")


def contar_por_categoria(fotos):
    """Conta quantas fotos existem em cada categoria (uma foto pode ter várias)."""
    contagem = {}
    for foto in fotos:
        # Converter 'Natureza;Praia' numa lista ['Natureza', 'Praia']
        cats = dados.texto_para_lista(foto.get("categorias", ""))
        if not cats:
            cats = ["Sem categoria"]
        for c in cats:
            contagem[c] = contagem.get(c, 0) + 1
    return contagem


def contar_por_formato(fotos):
    """Conta quantas fotos existem de cada formato (JPEG, PNG, WEBP, etc.)."""
    contagem = {}
    for foto in fotos:
        fmt = foto.get("formato", "Desconhecido") or "Desconhecido"
        contagem[fmt] = contagem.get(fmt, 0) + 1
    return contagem


def grafico_categorias(fotos):
    """FN14 — Gera um gráfico de barras com a quantidade de imagens por categoria."""
    os.makedirs(PASTA_CHARTS, exist_ok=True)
    contagem = contar_por_categoria(fotos)

    # Se ainda não houver fotos, usar dados neutros para não dar erro
    nomes = list(contagem.keys()) if contagem else ["Sem dados"]
    valores = list(contagem.values()) if contagem else [0]

    # Criar figura e eixos com Matplotlib
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(nomes, valores, color="#3b82f6")
    ax.set_title("Quantidade de Imagens por Categoria")
    ax.set_xlabel("Categoria")
    ax.set_ylabel("Número de Fotos")
    ax.grid(axis="y", linestyle="--", alpha=0.5)

    caminho_img = os.path.join(PASTA_CHARTS, "categorias.png")
    fig.savefig(caminho_img, bbox_inches="tight")
    plt.close(fig)  # Libertar memória

    return "charts/categorias.png"


def grafico_formatos(fotos):
    """FN14 — Gera um gráfico circular (pizza) com a distribuição por formato."""
    os.makedirs(PASTA_CHARTS, exist_ok=True)
    contagem = contar_por_formato(fotos)

    nomes = list(contagem.keys()) if contagem else ["Sem dados"]
    valores = list(contagem.values()) if contagem else [1]

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.pie(valores, labels=nomes, autopct="%1.0f%%", startangle=90)
    ax.set_title("Distribuição por Formato de Ficheiro")

    caminho_img = os.path.join(PASTA_CHARTS, "formatos.png")
    fig.savefig(caminho_img, bbox_inches="tight")
    plt.close(fig)

    return "charts/formatos.png"