"""
app.py — Servidor Flask do Lumina Lab (Versão simplificada para 1.º ano).

Este ficheiro trata apenas de:
- Receber os pedidos do browser (rotas GET e POST)
- Guardar e verificar quem tem sessão iniciada (session)
- Chamar as funções dos outros 3 módulos (gestao_dados, editor_imagem e graficos)
- Devolver as páginas HTML com render_template() ou redirecionar com redirect()
"""

import os
from flask import Flask, render_template, request, redirect, url_for, session
from werkzeug.utils import secure_filename  # Limpa nomes de ficheiros (ex: tira espaços e acentos)

# Importamos os nossos 3 módulos criados para o projeto
import gestao_dados as dados
import editor_imagem as editor
import graficos

# Criar a aplicação Flask
app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or os.urandom(32)


# ---------------------------------------------------------------------------
# Funções auxiliares de sessão (substituem os decoradores complexos)
# ---------------------------------------------------------------------------

def obter_utilizador_atual():
    """Devolve um dicionário com os dados de quem está a usar o site agora."""
    return {
        "nome": session.get("nome", "Visitante"),
        "email": session.get("email"),          # Será None se for visitante
        "role": session.get("role", "visitante") # Pode ser: "visitante", "user" ou "admin"
    }


def esta_autenticado():
    """Devolve True se for 'user' ou 'admin', e False se for 'visitante'."""
    return session.get("role") in ("user", "admin")


# ---------------------------------------------------------------------------
# 1. Autenticação: Login, Registo e Logout (FN1, FN2)
# ---------------------------------------------------------------------------

@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():
    """Ecrã 1 — Permite fazer login, criar conta nova ou entrar como visitante."""
    mensagem_erro = ""  # Variável simples para mostrar erros no HTML se algo falhar

    if request.method == "POST":
        # Vemos qual botão foi clicado no formulário (visitante, registar ou entrar)
        acao = request.form.get("acao")

        # Caso 1: Entrar como visitante (apenas leitura)
        if acao == "visitante":
            session.clear()
            session["role"] = "visitante"
            return redirect(url_for("galeria"))

        # Caso 2: Registar um novo utilizador no users.csv
        elif acao == "registar":
            nome = request.form.get("nome", "")
            email = request.form.get("email", "")
            password = request.form.get("password", "")
            ok, resultado = dados.registar_utilizador(nome, email, password)

        # Caso 3: Login normal com email e password
        else:
            email = request.form.get("email", "")
            password = request.form.get("password", "")
            ok, resultado = dados.autenticar(email, password)

        # Se o login ou registo funcionou, guardamos os dados na sessão do browser
        if ok:
            session.clear()
            session["nome"] = resultado["nome"]
            session["email"] = resultado["email"]
            session["role"] = resultado["role"]

            # Se for admin vai para o painel admin; se for user vai para a galeria
            if resultado["role"] == "admin":
                return redirect(url_for("admin"))
            return redirect(url_for("galeria"))
        else:
            # Se falhou (ex: password errada), guardamos a mensagem para mostrar no HTML
            mensagem_erro = resultado

    return render_template("login.html", erro=mensagem_erro)


@app.route("/logout")
def logout():
    """Apaga a sessão atual e volta para o ecrã de login."""
    session.clear()
    return redirect(url_for("login"))


# ---------------------------------------------------------------------------
# 2. Galeria Principal, Upload, Álbuns e Filtros (FN3, FN4, FN5, FN7, FN8, FN17)
# ---------------------------------------------------------------------------

@app.route("/galeria")
def galeria():
    """Ecrã 2 — Mostra todas as fotos com pesquisa, filtros e ordenação."""
    # Ler parâmetros da barra de endereço (ex: /galeria?q=praia&ordem=data)
    termo = request.args.get("q", "")
    categoria = request.args.get("categoria", "Todas")
    album = request.args.get("album", "")
    ordem = request.args.get("ordem", "data")
    descendente = request.args.get("dir", "desc") == "desc"

    # Carregar todas as fotos do CSV e aplicar os filtros um a um
    fotos = dados.listar_fotos()
    fotos = dados.pesquisar_fotos(fotos, termo)
    fotos = dados.filtrar_por_categoria(fotos, categoria)
    if album != "":
        fotos = dados.filtrar_por_album(fotos, album)
    fotos = dados.ordenar_fotos(fotos, ordem, descendente)

    # Preparar dados extra para a barra lateral e recomendações
    eu = obter_utilizador_atual()
    if eu["email"] is not None:
        minhas_fotos = [f for f in dados.listar_fotos() if f["autor_email"] == eu["email"]]
        sugestoes = editor.sugerir_colagens(minhas_fotos)
        meus_albuns = dados.listar_albuns(eu["email"])
    else:
        sugestoes = []
        meus_albuns = []

    filtros_ativos = {
        "q": termo,
        "categoria": categoria,
        "album": album,
        "ordem": ordem,
        "dir": "desc" if descendente else "asc"
    }

    return render_template(
        "galeria.html",
        eu=eu,
        notificacoes=dados.listar_notificacoes(5),
        fotos=fotos,
        categorias=dados.listar_categorias(),
        albuns=meus_albuns,
        sugestoes=sugestoes,
        filtros=filtros_ativos
    )


@app.route("/upload", methods=["POST"])
def upload():
    """FN3 — Recebe uma fotografia do formulário e guarda-a na pasta e no CSV."""
    # Verificar permissão (visitantes não podem fazer upload)
    if not esta_autenticado():
        return redirect(url_for("login"))

    ficheiro = request.files.get("foto")

    # Validar se foi escolhido algum ficheiro e se a extensão é imagem
    if ficheiro is None or ficheiro.filename == "":
        return redirect(url_for("galeria"))
    if not dados.extensao_valida(ficheiro.filename):
        return redirect(url_for("galeria"))

    # Guardar o ficheiro físico na pasta static/uploads/ com tratamento de erros
    nome_seguro = secure_filename(ficheiro.filename)
    caminho_destino = os.path.join(dados.PASTA_UPLOADS, nome_seguro)
    try:
        ficheiro.save(caminho_destino)
    except IOError:
        return redirect(url_for("galeria"))

    # Ler título e categorias escolhidas e registar no fotos.csv
    titulo = request.form.get("nome") or nome_seguro
    categorias_escolhidas = request.form.getlist("categorias")
    dados.registar_foto(nome_seguro, titulo, session["email"], categorias_escolhidas)

    return redirect(url_for("galeria"))


@app.route("/foto/<int:id_foto>/eliminar", methods=["POST"])
def eliminar_foto(id_foto):
    """FN4 — Apaga a fotografia do CSV e do disco (só o autor ou admin)."""
    if not esta_autenticado():
        return redirect(url_for("login"))

    eh_admin = (session.get("role") == "admin")
    dados.eliminar_foto(id_foto, session["email"], eh_admin)
    return redirect(url_for("galeria"))


@app.route("/albuns", methods=["POST"])
def albuns():
    """FN7 — Cria ou elimina um álbum personalizado do utilizador."""
    if not esta_autenticado():
        return redirect(url_for("login"))

    acao = request.form.get("acao")
    if acao == "criar":
        nome_album = request.form.get("nome", "")
        dados.criar_album(nome_album, session["email"])
    elif acao == "eliminar":
        id_album = request.form.get("id")
        dados.eliminar_album(id_album)

    return redirect(url_for("galeria"))


# ---------------------------------------------------------------------------
# 3. Detalhe da Foto, Estúdio Pillow e Notas (FN6, FN9 a FN13, FN16)
# ---------------------------------------------------------------------------

@app.route("/foto/<int:id_foto>", methods=["GET", "POST"])
def detalhe_foto(id_foto):
    """Ecrã 3 — Mostra propriedades, notas e ferramentas de edição Pillow."""
    foto = dados.procurar_por_id("fotos", id_foto)
    if foto is None:
        return redirect(url_for("galeria"))

    # Converter texto separado por ';' em listas Python para mostrar etiquetas no HTML
    foto["lista_categorias"] = dados.texto_para_lista(foto["categorias"])
    foto["lista_albuns"] = dados.texto_para_lista(foto["albuns"])

    # Se o utilizador submeteu alguma ação (nota, categoria, álbum ou edição)
    if request.method == "POST":
        if not esta_autenticado():
            return redirect(url_for("detalhe_foto", id_foto=id_foto))

        acao = request.form.get("acao")

        # Usamos match-case (matéria dada nas aulas) para tratar cada botão do ecrã
        match acao:
            case "nota":
                texto_nota = request.form.get("texto", "")
                dados.adicionar_nota(id_foto, session["email"], texto_nota)

            case "eliminar_nota":
                id_nota = request.form.get("id_nota")
                eh_admin = (session.get("role") == "admin")
                dados.eliminar_nota(id_nota, session["email"], eh_admin)

            case "add_categoria":
                dados.associar(id_foto, "categorias", request.form.get("valor", ""))

            case "rem_categoria":
                dados.desassociar(id_foto, "categorias", request.form.get("valor", ""))

            case "add_album":
                dados.associar(id_foto, "albuns", request.form.get("valor", ""))

            case "rem_album":
                dados.desassociar(id_foto, "albuns", request.form.get("valor", ""))

            case "editar":
                operacao = request.form.get("operacao")
                novo_ficheiro = editor.aplicar_operacao(operacao, foto["ficheiro"], request.form)
                # FN13: Se a edição gerou uma nova imagem, registamos no catálogo sem apagar a original
                if novo_ficheiro is not None:
                    novo_titulo = f"{foto['nome']} ({operacao})"
                    dados.registar_foto(novo_ficheiro, novo_titulo, session["email"], foto["lista_categorias"])

        return redirect(url_for("detalhe_foto", id_foto=id_foto))

    # Preparar dados para mostrar na página (GET)
    eu = obter_utilizador_atual()
    outras = [f for f in dados.listar_fotos() if f["id"] != str(id_foto)]
    meus_albuns = dados.listar_albuns(eu["email"]) if eu["email"] is not None else []

    return render_template(
        "detalhe_foto.html",
        eu=eu,
        notificacoes=dados.listar_notificacoes(5),
        foto=foto,
        notas=dados.listar_notas(id_foto),
        relacionadas=dados.recomendar_relacionadas(foto),
        categorias=dados.listar_categorias(),
        albuns=meus_albuns,
        outras_fotos=outras
    )


@app.route("/colagem", methods=["POST"])
def colagem():
    """FN12 — Junta 2 ou mais fotos numa única imagem em grelha."""
    if not esta_autenticado():
        return redirect(url_for("login"))

    ficheiros = request.form.getlist("ficheiros")
    if len(ficheiros) < 2:
        return redirect(url_for("galeria"))

    colunas = int(request.form.get("colunas", 2))
    novo_ficheiro = editor.colagem(ficheiros, colunas)

    # FN13: Guardar a colagem criada como uma nova foto na galeria
    if novo_ficheiro is not None:
        dados.registar_foto(novo_ficheiro, "Colagem Lumina Lab", session["email"], [])

    return redirect(url_for("galeria"))


# ---------------------------------------------------------------------------
# 4. Dashboard Analítico com Matplotlib (FN14, FN15)
# ---------------------------------------------------------------------------

@app.route("/dashboard")
def dashboard():
    """Ecrã 4 — Gera gráficos estatísticos e mostra a tabela completa das fotos."""
    if not esta_autenticado():
        return redirect(url_for("login"))

    fotos = dados.listar_fotos()

    # Calcular o espaço total ocupado em KB somando a coluna tamanho_kb de cada foto
    total_kb = 0.0
    for f in fotos:
        if f["tamanho_kb"] != "":
            total_kb += float(f["tamanho_kb"])

    return render_template(
        "dashboard.html",
        eu=obter_utilizador_atual(),
        notificacoes=dados.listar_notificacoes(5),
        fotos=fotos,
        grafico_cat=graficos.grafico_categorias(fotos),
        grafico_fmt=graficos.grafico_formatos(fotos),
        total_kb=round(total_kb, 1)
    )


# ---------------------------------------------------------------------------
# 5. Painel de Administração (FN19, FN20)
# ---------------------------------------------------------------------------

@app.route("/admin", methods=["GET", "POST"])
def admin():
    """Ecrã 5 — Gestão de utilizadores, categorias e notificações globais."""
    # Só administradores podem entrar nesta rota
    if session.get("role") != "admin":
        return redirect(url_for("galeria"))

    if request.method == "POST":
        acao = request.form.get("acao")
        match acao:
            case "bloquear":
                dados.alternar_bloqueio(request.form.get("id"))
            case "criar_categoria":
                dados.criar_categoria(request.form.get("nome", ""), request.form.get("descricao", ""))
            case "eliminar_categoria":
                dados.eliminar_categoria(request.form.get("id"))
            case "notificar":
                texto = request.form.get("mensagem", "").strip()
                if texto != "":
                    dados.criar_notificacao(texto, tipo="admin")

        return redirect(url_for("admin"))

    return render_template(
        "admin.html",
        eu=obter_utilizador_atual(),
        notificacoes=dados.listar_notificacoes(5),
        tab=request.args.get("tab", "utilizadores"),
        utilizadores=dados.listar_utilizadores(),
        categorias=dados.listar_categorias(),
        historico=dados.listar_notificacoes(50)
    )


# ---------------------------------------------------------------------------
# Arranque do servidor
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    dados.garantir_ficheiros()  # Cria os CSVs caso ainda não existam
    app.run(debug=True)