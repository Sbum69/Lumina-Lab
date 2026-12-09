"""
gestao_dados.py — Camada de dados do Lumina Lab.

Toda a persistência é feita em ficheiros CSV na pasta dados/.
Em memória, cada ficheiro é tratado como uma LISTA DE DICIONÁRIOS
(uma linha do CSV = um dicionário com as colunas como chaves).

Campos com vários valores (categorias e álbuns de uma foto) são guardados
numa só coluna separados por ";"  ->  "Praia;Aniversários"
    texto -> lista : texto.split(";")
    lista -> texto : ";".join(lista)

Legenda dos marcadores:
    [FEITO]  já funciona no esqueleto
    [TODO]   falta implementar (ver o responsável no README)
"""

import csv
import os
from datetime import datetime

# ---------------------------------------------------------------------------
# Caminhos e estrutura dos ficheiros
# ---------------------------------------------------------------------------

PASTA_BASE = os.path.dirname(os.path.abspath(__file__))
PASTA_DADOS = os.path.join(PASTA_BASE, "dados")
PASTA_UPLOADS = os.path.join(PASTA_BASE, "static", "uploads")

FICHEIROS = {
    "users": "users.csv",
    "categorias": "categorias.csv",
    "albuns": "albuns.csv",
    "fotos": "fotos.csv",
    "notas": "notas.csv",
    "notificacoes": "notificacoes.csv",
}

COLUNAS = {
    "users": ["id", "nome", "email", "password", "role", "ativo"],
    "categorias": ["id", "nome", "descricao"],
    "albuns": ["id", "nome", "autor_email", "data_criacao"],
    "fotos": ["id", "ficheiro", "nome", "formato", "largura", "altura",
              "tamanho_kb", "categorias", "albuns", "autor_email", "data"],
    "notas": ["id", "id_foto", "autor_email", "texto", "data"],
    "notificacoes": ["id", "mensagem", "tipo", "data"],
}

EXTENSOES_VALIDAS = (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif")
SEPARADOR = ";"


# ---------------------------------------------------------------------------
# Funções genéricas de CSV  [FEITO]
# ---------------------------------------------------------------------------

def caminho(nome_tabela):
    """Devolve o caminho completo do CSV de uma tabela (ex.: 'fotos')."""
    return os.path.join(PASTA_DADOS, FICHEIROS[nome_tabela])


def ler_csv(nome_tabela):
    """
    Lê um CSV e devolve uma lista de dicionários.
    Se o ficheiro não existir ou estiver corrompido devolve uma lista vazia,
    para o servidor nunca ir abaixo por causa de um CSV.
    """
    try:
        with open(caminho(nome_tabela), "r", encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))
    except FileNotFoundError:
        return []
    except (IOError, csv.Error, UnicodeDecodeError) as erro:
        print(f"[gestao_dados] Erro a ler {nome_tabela}: {erro}")
        return []


def escrever_csv(nome_tabela, registos):
    """
    Reescreve o CSV inteiro com a lista de dicionários recebida.
    Devolve True se correu bem, False se houve erro.
    """
    try:
        with open(caminho(nome_tabela), "w", encoding="utf-8", newline="") as f:
            escritor = csv.DictWriter(f, fieldnames=COLUNAS[nome_tabela])
            escritor.writeheader()
            escritor.writerows(registos)
        return True
    except IOError as erro:
        print(f"[gestao_dados] Erro a escrever {nome_tabela}: {erro}")
        return False


def acrescentar(nome_tabela, registo):
    """Acrescenta um registo (dicionário) a uma tabela, atribuindo-lhe um id novo."""
    registos = ler_csv(nome_tabela)
    registo["id"] = str(proximo_id(registos))
    registos.append(registo)
    escrever_csv(nome_tabela, registos)
    return registo


def proximo_id(registos):
    """Devolve o próximo id livre (maior id + 1)."""
    ids = [int(r["id"]) for r in registos if r.get("id", "").isdigit()]
    return max(ids) + 1 if ids else 1


def procurar_por_id(nome_tabela, id_registo):
    """Devolve o registo com esse id ou None."""
    for r in ler_csv(nome_tabela):
        if r["id"] == str(id_registo):
            return r
    return None


def data_atual():
    """Data e hora atual em texto, formato ordenável: 2026-12-09 14:30."""
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def texto_para_lista(texto):
    """'Praia;Aniversários' -> ['Praia', 'Aniversários'] (ignora vazios)."""
    return [t.strip() for t in texto.split(SEPARADOR) if t.strip()] if texto else []


def lista_para_texto(lista):
    """['Praia', 'Aniversários'] -> 'Praia;Aniversários'."""
    return SEPARADOR.join(lista)


def garantir_ficheiros():
    """Cria a pasta dados/ e os CSV com cabeçalho caso ainda não existam."""
    os.makedirs(PASTA_DADOS, exist_ok=True)
    os.makedirs(PASTA_UPLOADS, exist_ok=True)
    for tabela in FICHEIROS:
        if not os.path.exists(caminho(tabela)):
            escrever_csv(tabela, [])


# ---------------------------------------------------------------------------
# Utilizadores  (FN1, FN2, FN19)
# ---------------------------------------------------------------------------

def procurar_utilizador(email):
    """Devolve o utilizador com esse email (sem distinguir maiúsculas) ou None.  [FEITO]"""
    email = email.strip().lower()
    for u in ler_csv("users"):
        if u["email"].lower() == email:
            return u
    return None


def registar_utilizador(nome, email, password):
    """
    FN1 — Regista um novo utilizador com role 'user' e ativo 'sim'.  [FEITO]
    Devolve (True, utilizador) ou (False, mensagem_de_erro).
    """
    nome, email = nome.strip(), email.strip().lower()
    if not nome or not email or not password:
        return False, "Preenche todos os campos."
    if "@" not in email:
        return False, "Email inválido."
    if procurar_utilizador(email):
        return False, "Já existe uma conta com esse email."
    novo = acrescentar("users", {
        "nome": nome, "email": email, "password": password,
        "role": "user", "ativo": "sim",
    })
    return True, novo


def autenticar(email, password):
    """
    FN2 — Verifica email e palavra-passe.  [FEITO]
    Devolve (True, utilizador) ou (False, mensagem_de_erro).
    Nota: a password está em texto simples para simplificar o trabalho.
    """
    u = procurar_utilizador(email)
    if u is None or u["password"] != password:
        return False, "Email ou palavra-passe errados."
    if u["ativo"] != "sim":
        return False, "Esta conta está bloqueada pelo administrador."
    return True, u


def listar_utilizadores():
    """FN19 — Lista todos os utilizadores (para o painel de admin).  [FEITO]"""
    return ler_csv("users")


def alternar_bloqueio(id_utilizador):
    """
    FN19 — Bloqueia um utilizador ativo ou desbloqueia um bloqueado.  [TODO]
    Passos: ler users, encontrar pelo id, trocar 'ativo' entre 'sim'/'nao', escrever.
    Devolve True se encontrou o utilizador.
    """
    # TODO
    return False


# ---------------------------------------------------------------------------
# Fotos  (FN3 a FN6)
# ---------------------------------------------------------------------------

def extensao_valida(nome_ficheiro):
    """True se o ficheiro tem uma extensão de imagem aceite.  [FEITO]"""
    return nome_ficheiro.lower().strip().endswith(EXTENSOES_VALIDAS)


def listar_fotos():
    """Devolve todas as fotos, já com 'categorias' e 'albuns' convertidos em listas.  [FEITO]"""
    fotos = ler_csv("fotos")
    for f in fotos:
        f["lista_categorias"] = texto_para_lista(f["categorias"])
        f["lista_albuns"] = texto_para_lista(f["albuns"])
    return fotos


def registar_foto(ficheiro, nome, autor_email, categorias=None, albuns=None):
    """
    FN3 — Regista no fotos.csv uma imagem já guardada em static/uploads/.  [TODO]
    Deve preencher formato, largura, altura (usar editor_imagem.ler_propriedades)
    e tamanho_kb (os.path.getsize(...) / 1024), data e as listas com ";".join().
    Devolve o registo criado ou None em caso de erro.
    """
    # TODO
    return None


def eliminar_foto(id_foto, email_pedinte, is_admin=False):
    """
    FN5 — Elimina a foto do CSV e o ficheiro físico (os.remove).  [TODO]
    Só o autor ou um admin podem eliminar. Apagar também as notas dessa foto.
    Usar os.path.exists() antes de os.remove() e try/except para erros.
    Devolve (True, mensagem) ou (False, mensagem).
    """
    # TODO
    return False, "Ainda não implementado."


def pesquisar_fotos(fotos, termo):
    """FN6 — Filtra fotos cujo nome contém o termo (sem distinguir maiúsculas).  [FEITO]"""
    termo = termo.strip().lower()
    if not termo:
        return fotos
    return [f for f in fotos if termo in f["nome"].lower()]


def filtrar_por_categoria(fotos, categoria):
    """FN6 — Mantém só as fotos que têm essa categoria (uma foto pode ter várias).  [FEITO]"""
    if not categoria or categoria == "Todas":
        return fotos
    return [f for f in fotos if categoria in texto_para_lista(f["categorias"])]


def filtrar_por_album(fotos, nome_album):
    """FN7 — Mantém só as fotos de um álbum personalizado.  [TODO]"""
    # TODO: igual a filtrar_por_categoria mas com a coluna 'albuns'
    return fotos


def ordenar_fotos(fotos, criterio="data", descendente=True):
    """
    FN6 — Ordena por 'nome', 'data' ou 'tamanho'.  [FEITO]
    Usa sorted(..., key=lambda x: ...).
    """
    chaves = {
        "nome": lambda f: f["nome"].lower(),
        "data": lambda f: f["data"],
        "tamanho": lambda f: float(f["tamanho_kb"] or 0),
    }
    chave = chaves.get(criterio, chaves["data"])
    return sorted(fotos, key=chave, reverse=descendente)


# ---------------------------------------------------------------------------
# Categorias e álbuns  (FN7 a FN9, FN20)
# ---------------------------------------------------------------------------

def listar_categorias():
    """Lista as categorias globais (geridas pelo admin).  [FEITO]"""
    return ler_csv("categorias")


def criar_categoria(nome, descricao=""):
    """FN20 — Cria uma categoria nova se o nome ainda não existir.  [TODO]"""
    # TODO
    return None


def eliminar_categoria(id_categoria):
    """
    FN20 — Elimina uma categoria e retira-a de todas as fotos.  [TODO]
    Dica: para cada foto, lista = texto_para_lista(...); remove; lista_para_texto(...).
    """
    # TODO
    return False


def listar_albuns(autor_email=None):
    """Lista os álbuns personalizados (todos ou só os de um autor).  [FEITO]"""
    albuns = ler_csv("albuns")
    if autor_email:
        albuns = [a for a in albuns if a["autor_email"] == autor_email]
    return albuns


def criar_album(nome, autor_email):
    """FN7 — Cria um álbum personalizado e gera uma notificação automática.  [TODO]"""
    # TODO: acrescentar("albuns", {...}) e criar_notificacao(..., tipo="auto")
    return None


def eliminar_album(id_album):
    """
    FN7 — Elimina o álbum SEM apagar as fotos originais:  [TODO]
    só remove o nome do álbum da coluna 'albuns' de cada foto.
    """
    # TODO
    return False


def associar(id_foto, coluna, valor):
    """
    FN8/FN9 — Junta uma categoria ou álbum a uma foto.  [TODO]
    coluna é 'categorias' ou 'albuns'. Não duplicar valores.
    """
    # TODO
    return False


def desassociar(id_foto, coluna, valor):
    """FN8/FN9 — Retira uma categoria ou álbum de uma foto.  [TODO]"""
    # TODO
    return False


# ---------------------------------------------------------------------------
# Notas  (FN16)
# ---------------------------------------------------------------------------

def listar_notas(id_foto):
    """FN16 — Notas de uma foto, mais recentes primeiro.  [FEITO]"""
    notas = [n for n in ler_csv("notas") if n["id_foto"] == str(id_foto)]
    return sorted(notas, key=lambda n: n["data"], reverse=True)


def adicionar_nota(id_foto, autor_email, texto):
    """FN16 — Acrescenta uma nota a uma foto (ignora texto vazio).  [TODO]"""
    # TODO
    return None


def eliminar_nota(id_nota, email_pedinte, is_admin=False):
    """FN16 — Apaga uma nota (só o autor da nota ou um admin).  [TODO]"""
    # TODO
    return False


# ---------------------------------------------------------------------------
# Recomendações e notificações  (FN17, FN18, FN20)
# ---------------------------------------------------------------------------

def recomendar_relacionadas(foto, limite=4):
    """
    FN17 — Fotos relacionadas: as que partilham mais categorias com a foto dada.  [TODO]
    Ideia: para cada outra foto, contar categorias em comum; ordenar pelo total.
    """
    # TODO
    return []


def criar_notificacao(mensagem, tipo="auto"):
    """FN18/FN20 — Cria uma notificação. tipo: 'auto' (sistema) ou 'admin' (global).  [FEITO]"""
    return acrescentar("notificacoes", {
        "mensagem": mensagem.strip(), "tipo": tipo, "data": data_atual(),
    })


def listar_notificacoes(limite=20):
    """FN18 — Notificações mais recentes primeiro.  [FEITO]"""
    notifs = sorted(ler_csv("notificacoes"), key=lambda n: n["data"], reverse=True)
    return notifs[:limite]
