# editor_imagem.py — Laboratório de processamento de imagem com Pillow (PIL).

import os
from datetime import datetime
from PIL import Image, ImageOps

# Caminho para a pasta onde ficam guardadas todas as imagens
PASTA_BASE = os.path.dirname(os.path.abspath(__file__))
PASTA_UPLOADS = os.path.join(PASTA_BASE, "static", "uploads")


def ler_propriedades(nome_ficheiro):
    """Lê formato, largura, altura e tamanho (KB) de uma imagem em static/uploads/."""
    caminho = os.path.join(PASTA_UPLOADS, nome_ficheiro)
    if not os.path.exists(caminho):
        return None

    try:
        with Image.open(caminho) as img:
            largura, altura = img.size
            formato = img.format or "JPEG"
        tamanho_kb = round(os.path.getsize(caminho) / 1024, 1)
        return {
            "formato": formato,
            "largura": largura,
            "altura": altura,
            "tamanho_kb": tamanho_kb
        }
    except IOError:
        return None


def abrir(nome_ficheiro):
    """Abre uma imagem da pasta uploads e devolve o objeto PIL.Image (ou None se falhar)."""
    caminho = os.path.join(PASTA_UPLOADS, nome_ficheiro)
    if not os.path.exists(caminho):
        return None
    try:
        img = Image.open(caminho)
        img.load()  # Carrega os píxeis em memória para fechar o ficheiro em segurança
        return img
    except IOError:
        return None


def guardar(imagem, nome_original, sufixo):
    """FN13 — Guarda a imagem editada como NOVO ficheiro sem apagar o original."""
    # Separar o nome da extensão (ex: 'praia.jpg' -> base='praia', ext='.jpg')
    base, ext = os.path.splitext(nome_original)
    if ext.lower() not in (".jpg", ".jpeg", ".png", ".webp", ".bmp"):
        ext = ".jpg"

    # Criar nome único com carimbo de tempo para não sobrepor edições anteriores
    carimbo = datetime.now().strftime("%H%M%S")
    novo_nome = f"{base}_{sufixo}_{carimbo}{ext}"
    caminho_destino = os.path.join(PASTA_UPLOADS, novo_nome)

    try:
        # Se for guardar como JPEG, garantir modo RGB (JPEG não suporta transparência RGBA)
        if ext.lower() in (".jpg", ".jpeg") and imagem.mode != "RGB":
            imagem = imagem.convert("RGB")
        imagem.save(caminho_destino)
        return novo_nome
    except IOError as erro:
        print("Erro ao guardar imagem editada:", erro)
        return None


def filtro_pb(nome_ficheiro):
    """Modelo já feito (FN10): converte a imagem para Preto e Branco (escala de cinzentos)."""
    imagem = abrir(nome_ficheiro)
    if imagem is None:
        return None
    cinza = imagem.convert("L")
    return guardar(cinza, nome_ficheiro, "pb")


 # filtro de coisas acima 
def filtro_negativo(nome_ficheiro):
    """FN10 — Inverte as cores da imagem (efeito negativo) e guarda como novo ficheiro."""
    # 1. Abrir a imagem da pasta static/uploads/
    imagem = abrir(nome_ficheiro)
    if imagem is None:
        return None

    # 2. Converter para RGB (obrigatório para o invert funcionar) e inverter cores
    rgb = imagem.convert("RGB")
    invertida = ImageOps.invert(rgb)

    # 3. Guardar como novo ficheiro (ex: foto_negativo_194500.jpg)
    return guardar(invertida, nome_ficheiro, "negativo")


def filtro_sepia(nome_ficheiro):
    """FN10 — Aplica um tom sépia (fotografia antiga) e guarda como novo ficheiro."""
    # 1. Abrir a imagem
    imagem = abrir(nome_ficheiro)
    if imagem is None:
        return None
    
    cinza = imagem.convert("L")
    sepia = ImageOps.colorize(cinza, "#704214", "#FFF0C0")
    return guardar(sepia, nome_ficheiro, "sepia")

# o rodar, redimensionar e recortar são funções de edição de imagem que permitem modificar a imagem original de diferentes maneiras.
def rodar(nome_ficheiro, graus):
    """FN11 — Roda a imagem pelos graus indicados (ex: 90, -90, 180) e guarda como nova."""
    imagem = abrir(nome_ficheiro)
    if imagem is None:
        return None

    # expand=True ajusta a largura/altura da imagem para não cortar os cantos ao rodar
    rodada = imagem.rotate(graus, expand=True)
    return guardar(rodada, nome_ficheiro, f"rodar_{graus}")


def redimensionar(nome_ficheiro, largura, altura):
    """FN11 — Altera a resolução da imagem para (largura, altura) em píxeis."""
    # Validar se os valores são positivos antes de abrir a imagem
    if largura <= 0 or altura <= 0:
        return None

    imagem = abrir(nome_ficheiro)
    if imagem is None:
        return None

    # .resize() recebe um tuplo (largura, altura)
    redimensionada = imagem.resize((largura, altura))
    return guardar(redimensionada, nome_ficheiro, f"{largura}x{altura}")


def recortar(nome_ficheiro, esq, topo, dir, baixo):
    """FN11 — Recorta uma caixa retangular (esq, topo, dir, baixo) da imagem."""
    imagem = abrir(nome_ficheiro)
    if imagem is None:
        return None

    # Validar se as coordenadas fazem sentido e cabem dentro da imagem original
    if esq < 0 or topo < 0 or dir <= esq or baixo <= topo:
        return None
    if dir > imagem.width or baixo > imagem.height:
        return None

    # .crop() recebe um tuplo com as 4 coordenadas: (esquerda, topo, direita, baixo)
    recortada = imagem.crop((esq, topo, dir, baixo))
    return guardar(recortada, nome_ficheiro, "recorte")