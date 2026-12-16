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



# aqui começa a parte de colagem e sobreposição de imagens
def colagem(lista_ficheiros, colunas=2, lado=300):
    """FN12 — Junta 2 ou mais imagens numa grelha e guarda como nova foto."""
    if len(lista_ficheiros) < 2 or colunas < 1:
        return None

    imagens = []
    for nome in lista_ficheiros:
        img = abrir(nome)
        if img is not None:
            imagens.append(img.convert("RGB").resize((lado, lado)))

    if len(imagens) < 2:
        return None

    linhas = (len(imagens) + colunas - 1) // colunas
    tela = Image.new("RGB", (colunas * lado, linhas * lado), (255, 255, 255))

    for i, img in enumerate(imagens):
        x = (i % colunas) * lado
        y = (i // colunas) * lado
        tela.paste(img, (x, y))

    return guardar(tela, "colagem.jpg", "grelha")


def sobreposicao(nome_base, nome_topo, transparencia=0.4):
    """FN12 — Mistura duas imagens usando Image.blend."""
    base = abrir(nome_base)
    topo = abrir(nome_topo)
    if base is None or topo is None:
        return None

    base_rgb = base.convert("RGB")
    topo_rgb = topo.convert("RGB").resize(base_rgb.size)
    mistura = Image.blend(base_rgb, topo_rgb, transparencia)
    return guardar(mistura, nome_base, "sobreposicao")


def sugerir_colagens(fotos_utilizador):
    """FN17 — Sugere pares de fotos da mesma categoria para colagem automática."""
    por_categoria = {}
    for foto in fotos_utilizador:
        cats = foto.get("categorias", "").split(";")
        for c in cats:
            c = c.strip()
            if c:
                por_categoria.setdefault(c, []).append(foto)

    sugestoes = []
    for cat, lista in por_categoria.items():
        if len(lista) >= 2:
            sugestoes.append({
                "categoria": cat,
                "fotos": [lista[0]["ficheiro"], lista[1]["ficheiro"]],
                "nomes": f"{lista[0]['nome']} + {lista[1]['nome']}"
            })
    return sugestoes


def aplicar_operacao(operacao, nome_ficheiro, formulario):
    """Encaminha o pedido do formulário HTML para a função Pillow correspondente."""
    match operacao:
        case "pb":
            return filtro_pb(nome_ficheiro)
        case "sepia":
            return filtro_sepia(nome_ficheiro)
        case "negativo":
            return filtro_negativo(nome_ficheiro)
        case "rodar":
            graus = int(formulario.get("graus", 90))
            return rodar(nome_ficheiro, graus)
        case "redimensionar":
            largura = int(formulario.get("largura", 0))
            altura = int(formulario.get("altura", 0))
            return redimensionar(nome_ficheiro, largura, altura)
        case "recortar":
            esq = int(formulario.get("esq", 0))
            topo = int(formulario.get("topo", 0))
            dir = int(formulario.get("dir", 0))
            baixo = int(formulario.get("baixo", 0))
            return recortar(nome_ficheiro, esq, topo, dir, baixo)
        case "sobreposicao":
            topo = formulario.get("ficheiro_topo", "")
            alpha = float(formulario.get("transparencia", 0.4))
            return sobreposicao(nome_ficheiro, topo, alpha)
        case _:
            return None


# para fazer preview do resultado da edição sem alterar a foto original, podemos guardar a imagem editada com um nome temporário e depois, se o utilizador confirmar, podemos substituir a foto original pelo preview.
def guardar_definitivo(nome_preview, nome_original, sufixo):
    """Converte o ficheiro temporário de pré-visualização num ficheiro final."""
    img = abrir(nome_preview)
    if img is None:
        return None
    novo_nome = guardar(img, nome_original, sufixo)
    caminho_prev = os.path.join(PASTA_UPLOADS, nome_preview)
    if os.path.exists(caminho_prev):
        os.remove(caminho_prev)
    return novo_nome