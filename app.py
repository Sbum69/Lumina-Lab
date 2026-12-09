"""
app.py — Servidor Flask do Lumina Lab.

Responsável apenas por: rotas, sessões e permissões.
A lógica de dados está em gestao_dados.py, a de imagem em editor_imagem.py
e os gráficos em graficos.py. Aqui só se chamam essas funções.

Perfis (guardados em session["role"]):
    visitante -> só vê a galeria e o detalhe das fotos
    user      -> carrega, edita, comenta, gere os seus álbuns
    admin     -> tudo + painel de administração

Correr:  python app.py   ->   http://127.0.0.1:5000
"""

import os
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.utils import secure_filename

import gestao_dados as dados
import editor_imagem as editor
import graficos

app = Flask(__name__)
app.secret_key = "muda-esta-chave-lumina-lab"   # necessário para usar session
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024  # uploads até 20 MB


# ---------------------------------------------------------------------------
# Permissões  [FEITO]
# ---------------------------------------------------------------------------

def utilizador_atual():
    """Devolve um dicionário com nome, email e role da sessão (ou visitante)."""
    return {
        "nome": session.get("nome", "Visitante"),
        "email": session.get("email"),
        "role": session.get("role", "visitante"),
    }


def login_obrigatorio(funcao):
    """Decorador: só deixa passar utilizadores autenticados (user ou admin)."""
    @wraps(funcao)
    def interior(*args, **kwargs):
        if session.get("role") not in ("user", "admin"):
            flash("Tens de iniciar sessão para fazer isso.")
            return redirect(url_for("login"))
        return funcao(*args, **kwargs)
    return interior


def admin_obrigatorio(funcao):
    """Decorador: só deixa passar administradores."""
    @wraps(funcao)
    def interior(*args, **kwargs):
        if session.get("role") != "admin":
            flash("Área reservada a administradores.")
            return redirect(url_for("galeria"))
        return funcao(*args, **kwargs)
    return interior


@app.context_processor
def variaveis_globais():
    """Disponibiliza 'eu' e as notificações em todos os templates."""
    return {"eu": utilizador_atual(), "notificacoes": dados.listar_notificacoes(5)}


# ---------------------------------------------------------------------------
# Contas  (FN1, FN2)  [FEITO]
# ---------------------------------------------------------------------------

@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():
    """Ecrã 1 — login, registo ou entrada como visitante."""
    if request.method == "POST":
        acao = request.form.get("acao")
        if acao == "visitante":
            session.clear()
            session["role"] = "visitante"
            return redirect(url_for("galeria"))
        if acao == "registar":
            ok, resultado = dados.registar_utilizador(
                request.form.get("nome", ""), request.form.get("email", ""),
                request.form.get("password", ""))
        else:
            ok, resultado = dados.autenticar(
                request.form.get("email", ""), request.form.get("password", ""))
        if ok:
            session.clear()
            session["nome"] = resultado["nome"]
            session["email"] = resultado["email"]
            session["role"] = resultado["role"]
            return redirect(url_for("admin" if resultado["role"] == "admin" else "galeria"))
        flash(resultado)
    return render_template("login.html")


@app.route("/logout")
def logout():
    """Termina a sessão."""
    session.clear()
    return redirect(url_for("login"))


# ---------------------------------------------------------------------------
# Galeria  (FN3, FN4, FN6, FN7, FN17, FN18)
# ---------------------------------------------------------------------------

@app.route("/galeria")
def galeria():
    """Ecrã 2 — pesquisa, filtro por categoria/álbum e ordenação via query string."""
    termo = request.args.get("q", "")
    categoria = request.args.get("categoria", "Todas")
    album = request.args.get("album", "")
    ordem = request.args.get("ordem", "data")
    descendente = request.args.get("dir", "desc") == "desc"

    fotos = dados.listar_fotos()
    fotos = dados.pesquisar_fotos(fotos, termo)
    fotos = dados.filtrar_por_categoria(fotos, categoria)
    if album:
        fotos = dados.filtrar_por_album(fotos, album)
    fotos = dados.ordenar_fotos(fotos, ordem, descendente)

    eu = utilizador_atual()
    minhas = [f for f in dados.listar_fotos() if f["autor_email"] == eu["email"]]
    sugestoes = editor.sugerir_colagens(minhas) if eu["email"] else []

    return render_template(
        "galeria.html", fotos=fotos, categorias=dados.listar_categorias(),
        albuns=dados.listar_albuns(eu["email"]) if eu["email"] else [],
        sugestoes=sugestoes, filtros={"q": termo, "categoria": categoria,
                                      "album": album, "ordem": ordem, "dir": "desc" if descendente else "asc"})


@app.route("/upload", methods=["POST"])
@login_obrigatorio
def upload():
    """FN3 — Upload de uma foto. Valida a extensão e guarda em static/uploads/."""
    ficheiro = request.files.get("foto")
    if not ficheiro or ficheiro.filename == "":
        flash("Escolhe um ficheiro.")
        return redirect(url_for("galeria"))
    if not dados.extensao_valida(ficheiro.filename):
        flash("Formato não suportado. Usa JPG, PNG, WEBP, BMP ou GIF.")
        return redirect(url_for("galeria"))

    nome_seguro = secure_filename(ficheiro.filename)
    try:
        ficheiro.save(os.path.join(dados.PASTA_UPLOADS, nome_seguro))
    except IOError:
        flash("Não foi possível guardar o ficheiro.")
        return redirect(url_for("galeria"))

    categorias = request.form.getlist("categorias")
    # TODO (FN3): dados.registar_foto(...) e dados.criar_notificacao(...)
    registo = dados.registar_foto(nome_seguro, request.form.get("nome") or nome_seguro,
                                  session["email"], categorias)
    flash("Foto carregada." if registo else "Upload guardado, mas falta registar_foto() no CSV.")
    return redirect(url_for("galeria"))


@app.route("/foto/<int:id_foto>/eliminar", methods=["POST"])
@login_obrigatorio
def eliminar_foto(id_foto):
    """FN5 — Só o autor (ou admin) elimina: CSV + ficheiro físico."""
    ok, msg = dados.eliminar_foto(id_foto, session["email"], session["role"] == "admin")
    flash(msg)
    return redirect(url_for("galeria"))


@app.route("/albuns", methods=["POST"])
@login_obrigatorio
def albuns():
    """FN7 — Criar ou eliminar um álbum personalizado (campo 'acao')."""
    acao = request.form.get("acao")
    if acao == "criar":
        dados.criar_album(request.form.get("nome", ""), session["email"])
    elif acao == "eliminar":
        dados.eliminar_album(request.form.get("id"))
    return redirect(request.referrer or url_for("galeria"))


# ---------------------------------------------------------------------------
# Detalhe e estúdio  (FN6, FN8-FN13, FN16, FN17)
# ---------------------------------------------------------------------------

@app.route("/foto/<int:id_foto>", methods=["GET", "POST"])
def detalhe_foto(id_foto):
    """Ecrã 3 — propriedades, notas, categorias/álbuns e ferramentas de edição."""
    foto = dados.procurar_por_id("fotos", id_foto)
    if foto is None:
        flash("Essa foto não existe.")
        return redirect(url_for("galeria"))
    foto["lista_categorias"] = dados.texto_para_lista(foto["categorias"])
    foto["lista_albuns"] = dados.texto_para_lista(foto["albuns"])

    if request.method == "POST":
        if session.get("role") not in ("user", "admin"):
            flash("Os visitantes só podem ver.")
            return redirect(url_for("detalhe_foto", id_foto=id_foto))
        acao = request.form.get("acao")
        if acao == "nota":
            dados.adicionar_nota(id_foto, session["email"], request.form.get("texto", ""))
        elif acao == "eliminar_nota":
            dados.eliminar_nota(request.form.get("id_nota"), session["email"], session["role"] == "admin")
        elif acao in ("add_categoria", "add_album"):
            coluna = "categorias" if acao == "add_categoria" else "albuns"
            dados.associar(id_foto, coluna, request.form.get("valor", ""))
        elif acao in ("rem_categoria", "rem_album"):
            coluna = "categorias" if acao == "rem_categoria" else "albuns"
            dados.desassociar(id_foto, coluna, request.form.get("valor", ""))
        elif acao == "editar":
            novo = editor.aplicar_operacao(request.form.get("operacao"), foto["ficheiro"], request.form)
            if novo:
                # TODO (FN13): registar o novo ficheiro como foto nova com dados.registar_foto(...)
                flash(f"Guardada como novo ficheiro: {novo}")
            else:
                flash("Operação ainda não implementada ou parâmetros inválidos.")
        return redirect(url_for("detalhe_foto", id_foto=id_foto))

    return render_template(
        "detalhe_foto.html", foto=foto, notas=dados.listar_notas(id_foto),
        relacionadas=dados.recomendar_relacionadas(foto),
        categorias=dados.listar_categorias(),
        albuns=dados.listar_albuns(session.get("email")) if session.get("email") else [],
        outras_fotos=[f for f in dados.listar_fotos() if f["id"] != str(id_foto)])


@app.route("/colagem", methods=["POST"])
@login_obrigatorio
def colagem():
    """FN12 — Cria uma colagem com as fotos escolhidas (checkboxes 'ficheiros')."""
    ficheiros = request.form.getlist("ficheiros")
    if len(ficheiros) < 2:
        flash("Escolhe pelo menos 2 fotos para a colagem.")
        return redirect(request.referrer or url_for("galeria"))
    novo = editor.colagem(ficheiros, int(request.form.get("colunas", 2)))
    flash(f"Colagem criada: {novo}" if novo else "colagem() ainda não implementada.")
    # TODO (FN12/FN13): registar a colagem como foto nova
    return redirect(url_for("galeria"))


# ---------------------------------------------------------------------------
# Dashboard  (FN14, FN15)
# ---------------------------------------------------------------------------

@app.route("/dashboard")
@login_obrigatorio
def dashboard():
    """Ecrã 4 — gráficos Matplotlib e tabela completa das imagens."""
    fotos = dados.listar_fotos()
    return render_template(
        "dashboard.html", fotos=fotos,
        grafico_cat=graficos.grafico_categorias(fotos),
        grafico_fmt=graficos.grafico_formatos(fotos),
        total_kb=round(sum(float(f["tamanho_kb"] or 0) for f in fotos), 1))


# ---------------------------------------------------------------------------
# Administração  (FN19, FN20)
# ---------------------------------------------------------------------------

@app.route("/admin", methods=["GET", "POST"])
@admin_obrigatorio
def admin():
    """Ecrã 5 — utilizadores, categorias e notificações globais."""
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
                if texto:
                    dados.criar_notificacao(texto, tipo="admin")
                    flash("Notificação enviada a todos os utilizadores.")
        return redirect(url_for("admin", tab=request.args.get("tab", "utilizadores")))

    return render_template(
        "admin.html", tab=request.args.get("tab", "utilizadores"),
        utilizadores=dados.listar_utilizadores(), categorias=dados.listar_categorias(),
        historico=dados.listar_notificacoes(50))


# ---------------------------------------------------------------------------
# Erros  [FEITO]
# ---------------------------------------------------------------------------

@app.errorhandler(413)
def ficheiro_grande(_erro):
    """Upload acima de 20 MB."""
    flash("O ficheiro excede o limite de 20 MB.")
    return redirect(url_for("galeria"))


if __name__ == "__main__":
    dados.garantir_ficheiros()
    app.run(debug=True)
