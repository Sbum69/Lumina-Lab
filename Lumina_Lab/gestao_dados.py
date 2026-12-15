
# gestao_dados.py — Núcleo base de leitura/escrita CSV e autenticação

import os # os é usado para manipular caminhos de ficheiros e pastas de forma portátil
import csv
from datetime import datetime

# 1. Definir os caminhos das pastas a partir da localização deste ficheiro
PASTA_BASE = os.path.dirname(os.path.abspath(__file__))
PASTA_DADOS = os.path.join(PASTA_BASE, "dados")
PASTA_UPLOADS = os.path.join(PASTA_BASE, "static", "uploads")

# 2. Definir as colunas exatas de cada ficheiro CSV (usado pelo DictWriter)
CABECALHOS = {
    "users": ["id", "nome", "email", "password", "role", "ativo"],
    "categorias": ["id", "nome", "descricao"],
    "albuns": ["id", "nome", "autor_email", "data_criacao"],
    "fotos": ["id", "ficheiro", "nome", "formato", "largura", "altura",
              "tamanho_kb", "categorias", "albuns", "autor_email", "data"],
    "notas": ["id", "id_foto", "autor_email", "texto", "data"],
    "notificacoes": ["id", "mensagem", "tipo", "data"],
}


# ---------------------------------------------------------------------------
# Funções auxiliares de texto e datas (M01.4)
# ---------------------------------------------------------------------------

def data_atual():
    """Devolve a data e hora atual formatada (ex: '2026-12-15 18:30')."""
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def texto_para_lista(texto):
    """Converte 'Natureza;Praia' numa lista ['Natureza', 'Praia']."""
    if not texto or texto.strip() == "":
        return []
    return [item.strip() for item in texto.split(";") if item.strip() != ""]


def lista_para_texto(lista):
    """Converte ['Natureza', 'Praia'] numa string 'Natureza;Praia' para guardar no CSV."""
    if not lista:
        return ""
    return ";".join(lista)


# ---------------------------------------------------------------------------
# Funções base de leitura e escrita CSV (M02.4 e M01.6)
# ---------------------------------------------------------------------------

def ler_csv(tabela):
    """Lê um ficheiro CSV da pasta dados/ e devolve uma lista de dicionários."""
    caminho = os.path.join(PASTA_DADOS, f"{tabela}.csv")
    if not os.path.exists(caminho):
        return []

    try:
        with open(caminho, mode="r", encoding="utf-8", newline="") as ficheiro:
            leitor = csv.DictReader(ficheiro)
            return list(leitor)  # Converte o leitor numa lista de dicionários
    except IOError as erro:
        print(f"Erro ao ler {tabela}.csv:", erro)
        return []


def escrever_csv(tabela, registos):
    """Reescreve um ficheiro CSV inteiro a partir de uma lista de dicionários."""
    caminho = os.path.join(PASTA_DADOS, f"{tabela}.csv")
    colunas = CABECALHOS[tabela]

    try:
        with open(caminho, mode="w", encoding="utf-8", newline="") as ficheiro:
            escritor = csv.DictWriter(ficheiro, fieldnames=colunas)
            escritor.writeheader()      # Escreve a 1.ª linha com os nomes das colunas
            escritor.writerows(registos) # Escreve todas as linhas
        return True
    except IOError as erro:
        print(f"Erro ao escrever {tabela}.csv:", erro)
        return False


def acrescentar(tabela, novo_registo):
    """Calcula o próximo ID disponível, junta o registo ao CSV e devolve-o."""
    registos = ler_csv(tabela)

    # Calcular o maior ID atual para gerar um ID único (auto-incremento simples)
    maior_id = 0
    for item in registos:
        if int(item["id"]) > maior_id:
            maior_id = int(item["id"])

    novo_registo["id"] = str(maior_id + 1)
    registos.append(novo_registo)
    escrever_csv(tabela, registos)
    return novo_registo


def procurar_por_id(tabela, id_procurado):
    """Procura e devolve um único dicionário pelo seu 'id' (ou None se não existir)."""
    for item in ler_csv(tabela):
        if item["id"] == str(id_procurado):
            return item
    return None


# ---------------------------------------------------------------------------
# Inicialização automática dos ficheiros CSV de teste
# ---------------------------------------------------------------------------

def garantir_ficheiros():
    """Cria as pastas e preenche dados iniciais se os CSVs ainda estiverem vazios."""
    os.makedirs(PASTA_DADOS, exist_ok=True)
    os.makedirs(PASTA_UPLOADS, exist_ok=True)

    # Criar utilizadores iniciais (Marta e Admin) se users.csv não existir ou estiver vazio
    if len(ler_csv("users")) == 0:
        escrever_csv("users", [
            {"id": "1", "nome": "Marta Silva", "email": "marta@lumina.pt",
             "password": "marta123", "role": "user", "ativo": "sim"},
            {"id": "2", "nome": "Administrador", "email": "admin@lumina.pt",
             "password": "admin123", "role": "admin", "ativo": "sim"},
        ])

    # Criar categorias base se categorias.csv estiver vazio
    if len(ler_csv("categorias")) == 0:
        escrever_csv("categorias", [
            {"id": "1", "nome": "Natureza", "descricao": "Paisagens e ar livre"},
            {"id": "2", "nome": "Cidades", "descricao": "Arquitetura e ambiente urbano"},
            {"id": "3", "nome": "Praia", "descricao": "Mar, areia e verão"},
        ])

    # Garantir que os restantes CSVs têm pelo menos o cabeçalho criado
    for tabela in ("albuns", "fotos", "notas", "notificacoes"):
        caminho = os.path.join(PASTA_DADOS, f"{tabela}.csv")
        if not os.path.exists(caminho) or os.path.getsize(caminho) == 0:
            escrever_csv(tabela, [])


# ---------------------------------------------------------------------------
# Autenticação básica (FN1, FN2)
# ---------------------------------------------------------------------------

def autenticar(email, password):
    """Valida email e password no users.csv. Devolve (True, user) ou (False, erro)."""
    email_limpo = email.strip().lower()
    for user in ler_csv("users"):
        if user["email"].lower() == email_limpo and user["password"] == password:
            if user["ativo"] != "sim":
                return False, "Esta conta está bloqueada pelo administrador."
            return True, user
    return False, "Email ou palavra-passe incorretos."