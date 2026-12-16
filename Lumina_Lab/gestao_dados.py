import os
import csv
from datetime import datetime
import editor_imagem

PASTA_BASE = os.path.dirname(os.path.abspath(__file__))
PASTA_DADOS = os.path.join(PASTA_BASE, "dados")
PASTA_UPLOADS = os.path.join(PASTA_BASE, "static", "uploads")

CABECALHOS = {
    "users": ["id", "nome", "email", "password", "role", "ativo"],
    "categorias": ["id", "nome", "descricao"],
    "albuns": ["id", "nome", "autor_email", "data_criacao"],
    "fotos": ["id", "ficheiro", "nome", "formato", "largura", "altura",
              "tamanho_kb", "categorias", "albuns", "autor_email", "data"],
    "notas": ["id", "id_foto", "autor_email", "texto", "data"],
    "notificacoes": ["id", "mensagem", "tipo", "data"],
}


def data_atual():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def texto_para_lista(texto):
    if not texto or texto.strip() == "":
        return []
    return [item.strip() for item in texto.split(";") if item.strip() != ""]


def lista_para_texto(lista):
    if not lista:
        return ""
    return ";".join(lista)


def ler_csv(tabela):
    caminho = os.path.join(PASTA_DADOS, f"{tabela}.csv")
    if not os.path.exists(caminho):
        return []

    try:
        with open(caminho, mode="r", encoding="utf-8", newline="") as ficheiro:
            leitor = csv.DictReader(ficheiro)
            return list(leitor)
    except IOError as erro:
        print(f"Erro ao ler {tabela}.csv:", erro)
        return []


def escrever_csv(tabela, registos):
    caminho = os.path.join(PASTA_DADOS, f"{tabela}.csv")
    colunas = CABECALHOS[tabela]

    try:
        with open(caminho, mode="w", encoding="utf-8", newline="") as ficheiro:
            escritor = csv.DictWriter(ficheiro, fieldnames=colunas)
            escritor.writeheader()
            escritor.writerows(registos)
        return True
    except IOError as erro:
        print(f"Erro ao escrever {tabela}.csv:", erro)
        return False


def acrescentar(tabela, novo_registo):
    registos = ler_csv(tabela)
    maior_id = 0
    for item in registos:
        if int(item["id"]) > maior_id:
            maior_id = int(item["id"])

    novo_registo["id"] = str(maior_id + 1)
    registos.append(novo_registo)
    escrever_csv(tabela, registos)
    return novo_registo


def procurar_por_id(tabela, id_procurado):
    for item in ler_csv(tabela):
        if item["id"] == str(id_procurado):
            return item
    return None


def garantir_ficheiros():
    os.makedirs(PASTA_DADOS, exist_ok=True)
    os.makedirs(PASTA_UPLOADS, exist_ok=True)

    if len(ler_csv("users")) == 0:
        escrever_csv("users", [
            {"id": "1", "nome": "Marta Silva", "email": "marta@lumina.pt",
             "password": "marta123", "role": "user", "ativo": "sim"},
            {"id": "2", "nome": "Administrador", "email": "admin@lumina.pt",
             "password": "admin123", "role": "admin", "ativo": "sim"},
        ])

    if len(ler_csv("categorias")) == 0:
        escrever_csv("categorias", [
            {"id": "1", "nome": "Natureza", "descricao": "Paisagens e ar livre"},
            {"id": "2", "nome": "Cidades", "descricao": "Arquitetura e ambiente urbano"},
            {"id": "3", "nome": "Praia", "descricao": "Mar, areia e verão"},
        ])

    for tabela in ("albuns", "fotos", "notas", "notificacoes"):
        caminho = os.path.join(PASTA_DADOS, f"{tabela}.csv")
        if not os.path.exists(caminho) or os.path.getsize(caminho) == 0:
            escrever_csv(tabela, [])


def autenticar(email, password):
    email_limpo = email.strip().lower()
    for user in ler_csv("users"):
        if user["email"].lower() == email_limpo and user["password"] == password:
            if user["ativo"] != "sim":
                return False, "Esta conta está bloqueada pelo administrador."
            return True, user
    return False, "Email ou palavra-passe incorretos."


def registar_utilizador(nome, email, password):
    nome_limpo = nome.strip()
    email_limpo = email.strip().lower()

    if nome_limpo == "" or email_limpo == "" or password == "":
        return False, "Preenche todos os campos."

    for user in ler_csv("users"):
        if user["email"].lower() == email_limpo:
            return False, "Esse e-mail já está registado."

    novo = acrescentar("users", {
        "nome": nome_limpo,
        "email": email_limpo,
        "password": password,
        "role": "user",
        "ativo": "sim"
    })
    return True, novo


def extensao_valida(nome_ficheiro):
    if "." not in nome_ficheiro:
        return False
    ext = nome_ficheiro.rsplit(".", 1)[1].lower()
    return ext in ("jpg", "jpeg", "png", "webp", "bmp", "gif")


def listar_fotos():
    return ler_csv("fotos")


def registar_foto(ficheiro, nome, autor_email, categorias=None, albuns=None):
    props = editor_imagem.ler_propriedades(ficheiro)
    if props is None:
        return None

    nova = acrescentar("fotos", {
        "ficheiro": ficheiro,
        "nome": nome.strip(),
        "formato": props["formato"],
        "largura": props["largura"],
        "altura": props["altura"],
        "tamanho_kb": props["tamanho_kb"],
        "categorias": lista_para_texto(categorias or []),
        "albuns": lista_para_texto(albuns or []),
        "autor_email": autor_email,
        "data": data_atual(),
    })

    acrescentar("notificacoes", {
        "mensagem": f"Nova foto '{nome.strip()}' adicionada por {autor_email}.",
        "tipo": "auto",
        "data": data_atual(),
    })
    return nova


def eliminar_foto(id_foto, email_utilizador, eh_admin=False):
    foto = procurar_por_id("fotos", id_foto)
    if foto is None:
        return False, "Fotografia não encontrada."

    if foto["autor_email"].strip().lower() != (email_utilizador or "").strip().lower() and not eh_admin:
        return False, "Não tens permissão para eliminar esta fotografia."

    caminho_img = os.path.join(PASTA_UPLOADS, foto["ficheiro"])
    if os.path.exists(caminho_img):
        os.remove(caminho_img)

    fotos_restantes = [f for f in ler_csv("fotos") if f["id"] != str(id_foto)]
    escrever_csv("fotos", fotos_restantes)

    notas_restantes = [n for n in ler_csv("notas") if n["id_foto"] != str(id_foto)]
    escrever_csv("notas", notas_restantes)

    return True, "Fotografia eliminada com sucesso."


def listar_notas(id_foto):
    return [n for n in ler_csv("notas") if n["id_foto"] == str(id_foto)]


def adicionar_nota(id_foto, autor_email, texto):
    texto_limpo = texto.strip()
    if texto_limpo == "":
        return None
    return acrescentar("notas", {
        "id_foto": str(id_foto),
        "autor_email": autor_email,
        "texto": texto_limpo,
        "data": data_atual(),
    })


def eliminar_nota(id_nota, email_utilizador, eh_admin=False):
    nota = procurar_por_id("notas", id_nota)
    if nota is None:
        return False
    if nota["autor_email"].strip().lower() != (email_utilizador or "").strip().lower() and not eh_admin:
        return False
    restantes = [n for n in ler_csv("notas") if n["id"] != str(id_nota)]
    escrever_csv("notas", restantes)
    return True


def criar_album(nome, autor_email):
    """FN7 — Cria um álbum personalizado no albuns.csv e gera notificação."""
    nome_limpo = nome.strip()
    if nome_limpo == "":
        return None

    for a in ler_csv("albuns"):
        if a["nome"].lower() == nome_limpo.lower():
            return None

    novo = acrescentar("albuns", {
        "nome": nome_limpo,
        "autor_email": autor_email,
        "data_criacao": data_atual(),
    })

    acrescentar("notificacoes", {
        "mensagem": f"Novo álbum '{nome_limpo}' criado por {autor_email}.",
        "tipo": "auto",
        "data": data_atual(),
    })
    return novo


def eliminar_album(id_album, email_utilizador, eh_admin=False):
    """FN7 — Elimina um álbum sem apagar as fotografias originais."""
    album = procurar_por_id("albuns", id_album)
    if album is None:
        return False

    if album["autor_email"].strip().lower() != (email_utilizador or "").strip().lower() and not eh_admin:
        return False

    # Remover o álbum do albuns.csv
    restantes = [a for a in ler_csv("albuns") if a["id"] != str(id_album)]
    escrever_csv("albuns", restantes)

    # Remover a referência desse álbum nas fotos sem apagar as fotos
    fotos = ler_csv("fotos")
    for f in fotos:
        lista_a = texto_para_lista(f["albuns"])
        if album["nome"] in lista_a:
            lista_a.remove(album["nome"])
            f["albuns"] = lista_para_texto(lista_a)
    escrever_csv("fotos", fotos)
    return True


def associar(id_foto, coluna, valor):
    """FN8 / FN9 — Associa uma categoria ou álbum a uma fotografia (coluna='categorias' ou 'albuns')."""
    valor_limpo = valor.strip()
    if valor_limpo == "":
        return False

    fotos = ler_csv("fotos")
    for f in fotos:
        if f["id"] == str(id_foto):
            lista = texto_para_lista(f[coluna])
            if valor_limpo not in lista:
                lista.append(valor_limpo)
                f[coluna] = lista_para_texto(lista)
                escrever_csv("fotos", fotos)
            return True
    return False


def desassociar(id_foto, coluna, valor):
    """FN8 / FN9 — Remove uma categoria ou álbum de uma fotografia."""
    fotos = ler_csv("fotos")
    for f in fotos:
        if f["id"] == str(id_foto):
            lista = texto_para_lista(f[coluna])
            if valor in lista:
                lista.remove(valor)
                f[coluna] = lista_para_texto(lista)
                escrever_csv("fotos", fotos)
            return True
    return False