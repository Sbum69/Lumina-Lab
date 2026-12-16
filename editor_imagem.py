"""
editor_imagem.py — Laboratório de imagem do Lumina Lab (Pillow / PIL).

Regra de ouro (FN13): NUNCA alterar o ficheiro original.
Cada operação abre a imagem, aplica a alteração e guarda um NOVO ficheiro
em static/uploads/ com um nome derivado, ex.: praia.jpg -> praia_pb_1702.jpg

Legenda: [FEITO] já funciona · [TODO] falta implementar
"""

import os
from datetime import datetime
from PIL import Image, ImageOps

PASTA_BASE = os.path.dirname(os.path.abspath(__file__))
PASTA_UPLOADS = os.path.join(PASTA_BASE, "static", "uploads")


# ---------------------------------------------------------------------------
# Utilitários  [FEITO]
# ---------------------------------------------------------------------------

def caminho_upload(nome_ficheiro):
    """Caminho completo de um ficheiro dentro de static/uploads/."""
    return os.path.join(PASTA_UPLOADS, nome_ficheiro)


def nome_novo(nome_original, sufixo):
    """Gera um nome novo e único: 'praia.jpg' + 'pb' -> 'praia_pb_20261209143012.jpg'."""
    base, ext = os.path.splitext(nome_original)
    carimbo = datetime.now().strftime("%Y%m%d%H%M%S")
    return f"{base}_{sufixo}_{carimbo}{ext.lower() or '.png'}"


def abrir(nome_ficheiro):
    """Abre uma imagem de uploads/. Devolve a Image ou None se falhar."""
    try:
        return Image.open(caminho_upload(nome_ficheiro))
    except (FileNotFoundError, IOError) as erro:
        print(f"[editor_imagem] Não foi possível abrir {nome_ficheiro}: {erro}")
        return None


def guardar(imagem, nome_original, sufixo):
    """
    Guarda a imagem como NOVO ficheiro e devolve o nome criado (ou None).
    JPG não aceita transparência, por isso convertemos para RGB nesse caso.
    """
    novo = nome_novo(nome_original, sufixo)
    try:
        if novo.lower().endswith((".jpg", ".jpeg")) and imagem.mode not in ("RGB", "L"):
            imagem = imagem.convert("RGB")
        imagem.save(caminho_upload(novo))
        return novo
    except (IOError, ValueError) as erro:
        print(f"[editor_imagem] Erro a guardar {novo}: {erro}")
        return None


def ler_propriedades(nome_ficheiro):
    """
    Devolve um dicionário com formato, largura, altura e tamanho_kb.  [FEITO]
    Usado por gestao_dados.registar_foto (FN3) e na página de detalhe (FN6).
    """
    imagem = abrir(nome_ficheiro)
    if imagem is None:
        return None
    tamanho_kb = os.path.getsize(caminho_upload(nome_ficheiro)) / 1024
    return {
        "formato": imagem.format or os.path.splitext(nome_ficheiro)[1][1:].upper(),
        "largura": imagem.width,
        "altura": imagem.height,
        "tamanho_kb": round(tamanho_kb, 1),
    }


# ---------------------------------------------------------------------------
# Filtros  (FN10)
# ---------------------------------------------------------------------------

def filtro_pb(nome_ficheiro):
    """Preto e branco com .convert("L").  [FEITO — usar como exemplo para os outros]"""
    imagem = abrir(nome_ficheiro)
    if imagem is None:
        return None
    return guardar(imagem.convert("L"), nome_ficheiro, "pb")


def filtro_negativo(nome_ficheiro):
    """FN10 — Inverte as cores da imagem (efeito negativo) e guarda como novo ficheiro."""
    imagem = abrir(nome_ficheiro)
    if imagem is None:
        return None
    rgb = imagem.convert("RGB")
    invertida = ImageOps.invert(rgb)
    return guardar(invertida, nome_ficheiro, "negativo")
# Resumindo: O código acima define funções para
#  abrir, salvar e aplicar filtros a imagens usando a
# biblioteca Pillow. Ele inclui funções para aplicar filtros preto e branco,
#  negativo e sépia, além de utilitários para gerar nomes de arquivos
# únicos e ler propriedades de imagens. As funções de transformação e composição ainda estão marcadas como "TODO" para implementação futura.

def filtro_sepia(nome_ficheiro):
    """FN10 — Aplica um tom sépia (fotografia antiga) e guarda como novo ficheiro."""
    # 1. Abrir a imagem
    imagem = abrir(nome_ficheiro)
    if imagem is None:
        return None

    # 2. Converter primeiro para escala de cinzentos (modo 'L' = Luminância, 1 canal)
    cinza = imagem.convert("L")

    # 3. Colorir os pretos com castanho escuro (#704214) e os brancos com creme (#FFF0C0)
    sepia = ImageOps.colorize(cinza, "#704214", "#FFF0C0")

    # 4. Guardar como novo ficheiro com o sufixo '_sepia'
    return guardar(sepia, nome_ficheiro, "sepia")


# ---------------------------------------------------------------------------
# Transformações  (FN11)
# ---------------------------------------------------------------------------

def rodar(nome_ficheiro, graus=90):
    """Roda a imagem com .rotate(graus, expand=True).  [TODO]"""
    # TODO
    return None


def recortar(nome_ficheiro, esquerda, topo, direita, baixo):
    """
    Recorta com .crop((esquerda, topo, direita, baixo)).  [TODO]
    Validar com if que as coordenadas estão dentro da imagem e direita > esquerda.
    """
    # TODO
    return None


def redimensionar(nome_ficheiro, largura, altura):
    """Redimensiona com .resize((largura, altura)). Rejeitar valores <= 0.  [TODO]"""
    # TODO
    return None


# ---------------------------------------------------------------------------
# Composições  (FN12)
# ---------------------------------------------------------------------------

def colagem(lista_ficheiros, colunas=2, lado=400, nome_saida="colagem.png"):
    """
    Junta 2 ou mais fotos numa grelha.  [TODO]
    Passos:
      1. linhas = (len(lista) + colunas - 1) // colunas
      2. tela = Image.new("RGB", (colunas*lado, linhas*lado), "white")
      3. for i, nome in enumerate(lista): abrir, .resize((lado, lado)),
         tela.paste(img, ((i % colunas)*lado, (i // colunas)*lado))
      4. guardar(tela, nome_saida, "colagem")
    """
    # TODO
    return None


def sobreposicao(ficheiro_base, ficheiro_topo, transparencia=0.5):
    """
    Sobrepõe duas fotos com Image.blend(base, topo, alpha).  [TODO]
    As duas têm de ter o mesmo tamanho e modo: .convert("RGB") e .resize(base.size).
    """
    # TODO
    return None


# ---------------------------------------------------------------------------
# Despacho das operações (usado pela rota do estúdio)  [FEITO]
# ---------------------------------------------------------------------------

def aplicar_operacao(operacao, nome_ficheiro, parametros=None):
    """
    Recebe o nome da operação vinda do formulário e chama a função certa.
    Usa match-case (Python 3.10+). Devolve o nome do NOVO ficheiro ou None.
    """
    p = parametros or {}
    try:
        match operacao:
            case "pb":
                return filtro_pb(nome_ficheiro)
            case "sepia":
                return filtro_sepia(nome_ficheiro)
            case "negativo":
                return filtro_negativo(nome_ficheiro)
            case "rodar":
                return rodar(nome_ficheiro, int(p.get("graus", 90)))
            case "recortar":
                return recortar(nome_ficheiro, int(p["esquerda"]), int(p["topo"]),
                                int(p["direita"]), int(p["baixo"]))
            case "redimensionar":
                return redimensionar(nome_ficheiro, int(p["largura"]), int(p["altura"]))
            case "sobreposicao":
                return sobreposicao(nome_ficheiro, p["outra"], float(p.get("alpha", 0.5)))
            case _:
                return None
    except (KeyError, ValueError) as erro:
        print(f"[editor_imagem] Parâmetros inválidos para {operacao}: {erro}")
        return None


# ---------------------------------------------------------------------------
# Sugestão criativa automática  (FN17)
# ---------------------------------------------------------------------------

def sugerir_colagens(fotos_utilizador, maximo=3):
    """
    Propõe colagens automáticas a partir da coleção do utilizador.  [TODO]
    Recebe a lista de dicionários das fotos dele (com 'lista_categorias').
    Ideia: agrupar por categoria; cada categoria com 2+ fotos dá uma sugestão:
        {"titulo": "Colagem Praia", "ficheiros": [...até 4...], "categoria": "Praia"}
    Não cria ficheiros: só propõe. O utilizador carrega em "Criar" e aí usa-se colagem().
    """
    # TODO
    return []
