import os
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.utils import secure_filename

import gestao_dados as dados
import editor_imagem as editor
import graficos

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or os.urandom(32)


def obter_utilizador_atual():
    return {
        "nome": session.get("nome", "Visitante"),
        "email": session.get("email"),
        "role": session.get("role", "visitante"),
    }


def esta_autenticado():
    return session.get("role") in ("user", "admin")


@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():
    erro = ""
    if request.method == "POST":
        acao = request.form.get("acao")

        if acao == "visitante":
            session.clear()
            session["role"] = "visitante"
            return redirect(url_for("galeria"))

        elif acao == "registar":
            nome = request.form.get("nome", "")
            email = request.form.get("email", "")
            password = request.form.get("password", "")
            ok, resultado = dados.registar_utilizador(nome, email, password)
            if ok:
                session.clear()
                session["nome"] = resultado["nome"]
                session["email"] = resultado["email"]
                session["role"] = resultado["role"]
                return redirect(url_for("galeria"))
            else:
                erro = resultado

        else:
            email = request.form.get("email", "")
            password = request.form.get("password", "")
            ok, resultado = dados.autenticar(email, password)

            if ok:
                session.clear()
                session["nome"] = resultado["nome"]
                session["email"] = resultado["email"]
                session["role"] = resultado["role"]
                return redirect(url_for("galeria"))
            else:
                erro = resultado

    return render_template("login.html", erro=erro)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/galeria")
def galeria():
    fotos = dados.listar_fotos()
    eu = obter_utilizador_atual()

    q = request.args.get("q", "").strip()
    cat = request.args.get("categoria", "Todas")
    album = request.args.get("album", "").strip()
    ordem = request.args.get("ordem", "data")
    direcao = request.args.get("dir", "desc")

    if q:
        fotos = [f for f in fotos if q.lower() in f["nome"].lower()]
    if cat and cat != "Todas":
        fotos = [f for f in fotos if cat in dados.texto_para_lista(f["categorias"])]
    if album:
        fotos = [f for f in fotos if album in dados.texto_para_lista(f["albuns"])]

    if ordem == "tamanho_kb":
        fotos = sorted(fotos, key=lambda f: float(f["tamanho_kb"] or 0), reverse=(direcao == "desc"))
    else:
        fotos = sorted(fotos, key=lambda f: f.get(ordem, ""), reverse=(direcao == "desc"))

    filtros = {"q": q, "categoria": cat, "album": album, "ordem": ordem, "dir": direcao}

    sugestoes = []
    if eu["email"] is not None and hasattr(editor, "sugerir_colagens"):
        minhas = [f for f in fotos if f["autor_email"] == eu["email"]]
        sugestoes = editor.sugerir_colagens(minhas)

    return render_template(
        "galeria.html",
        eu=eu,
        notificacoes=dados.ler_csv("notificacoes")[:5],
        fotos=fotos,
        categorias=dados.ler_csv("categorias"),
        albuns=dados.ler_csv("albuns"),
        sugestoes=sugestoes,
        filtros=filtros
    )


@app.route("/upload", methods=["POST"])
def upload():
    if not esta_autenticado():
        return redirect(url_for("login"))

    ficheiro = request.files.get("foto")
    if ficheiro and ficheiro.filename != "" and dados.extensao_valida(ficheiro.filename):
        nome_seguro = secure_filename(ficheiro.filename)
        ficheiro.save(os.path.join(dados.PASTA_UPLOADS, nome_seguro))
        titulo = request.form.get("nome") or nome_seguro
        categorias = request.form.getlist("categorias")
        dados.registar_foto(nome_seguro, titulo, session["email"], categorias)
        flash("Fotografia carregada com sucesso.")

    return redirect(url_for("galeria"))


@app.route("/foto/<int:id_foto>/eliminar", methods=["POST"])
def eliminar_foto(id_foto):
    if not esta_autenticado():
        flash("Inicia sessão para eliminar fotografias.")
        return redirect(url_for("login"))

    ok, mensagem = dados.eliminar_foto(id_foto, session["email"], session.get("role") == "admin")
    flash(mensagem)
    return redirect(url_for("galeria"))


@app.route("/albuns", methods=["POST"])
def albuns():
    if not esta_autenticado():
        return redirect(url_for("login"))

    acao = request.form.get("acao")
    if acao == "criar":
        novo = dados.criar_album(request.form.get("nome", ""), session["email"])
        flash("Álbum criado com sucesso." if novo else "Não foi possível criar o álbum (nome vazio ou já existente).")
    elif acao == "eliminar":
        ok = dados.eliminar_album(request.form.get("id"), session["email"], session.get("role") == "admin")
        flash("Álbum eliminado." if ok else "Sem permissão para eliminar este álbum.")

    return redirect(url_for("galeria"))


@app.route("/colagem", methods=["POST"])
def colagem():
    if esta_autenticado() and hasattr(editor, "colagem"):
        ficheiros = request.form.getlist("ficheiros")
        if len(ficheiros) >= 2:
            colunas = int(request.form.get("colunas", 2))
            novo = editor.colagem(ficheiros, colunas)
            if novo:
                dados.registar_foto(novo, "Colagem", session["email"], [])
                flash("Colagem criada e guardada na galeria.")
    return redirect(url_for("galeria"))


@app.route("/foto/<int:id_foto>", methods=["GET", "POST"])
def detalhe_foto(id_foto):
    foto = dados.procurar_por_id("fotos", id_foto)
    if foto is None:
        return redirect(url_for("galeria"))

    foto["lista_categorias"] = dados.texto_para_lista(foto["categorias"])
    foto["lista_albuns"] = dados.texto_para_lista(foto["albuns"])

    preview_ficheiro = None
    if esta_autenticado():
        nome_temp = f"preview_{secure_filename(session['email'])}.jpg"
        if os.path.exists(os.path.join(dados.PASTA_UPLOADS, nome_temp)):
            preview_ficheiro = nome_temp

    if request.method == "POST" and esta_autenticado():
        acao = request.form.get("acao")

        if acao == "editar":
            operacao = request.form.get("operacao")
            gerado = editor.aplicar_operacao(operacao, foto["ficheiro"], request.form)
            if gerado is not None:
                caminho_gerado = os.path.join(dados.PASTA_UPLOADS, gerado)
                caminho_preview = os.path.join(dados.PASTA_UPLOADS, nome_temp)
                if os.path.exists(caminho_preview):
                    os.remove(caminho_preview)
                os.rename(caminho_gerado, caminho_preview)
                session["ultima_operacao"] = operacao

        elif acao == "guardar_preview" and preview_ficheiro:
            op = session.pop("ultima_operacao", "editada")
            nome_final = editor.guardar_definitivo(preview_ficheiro, foto["ficheiro"], op)
            if nome_final:
                dados.registar_foto(nome_final, f"{foto['nome']} ({op})", session["email"], foto["lista_categorias"])
                flash("Alteração guardada como nova foto na galeria.")

        elif acao == "descartar_preview" and preview_ficheiro:
            os.remove(os.path.join(dados.PASTA_UPLOADS, preview_ficheiro))
            session.pop("ultima_operacao", None)

        elif acao == "nota":
            dados.adicionar_nota(id_foto, session["email"], request.form.get("texto", ""))
            flash("Nota adicionada.")

        elif acao == "eliminar_nota":
            dados.eliminar_nota(request.form.get("id_nota"), session["email"], session.get("role") == "admin")
            flash("Nota eliminada.")

        elif acao in ("add_categoria", "add_album"):
            coluna = "categorias" if acao == "add_categoria" else "albuns"
            dados.associar(id_foto, coluna, request.form.get("valor", ""))
            flash("Associação adicionada.")

        elif acao in ("rem_categoria", "rem_album"):
            coluna = "categorias" if acao == "rem_categoria" else "albuns"
            dados.desassociar(id_foto, coluna, request.form.get("valor", ""))
            flash("Associação removida.")

        return redirect(url_for("detalhe_foto", id_foto=id_foto))

    outras = [f for f in dados.listar_fotos() if f["id"] != str(id_foto)]
    return render_template(
        "detalhe_foto.html",
        eu=obter_utilizador_atual(),
        notificacoes=dados.ler_csv("notificacoes")[:5],
        foto=foto,
        preview_ficheiro=preview_ficheiro,
        notas=dados.listar_notas(id_foto),
        relacionadas=[],
        categorias=dados.ler_csv("categorias"),
        albuns=dados.ler_csv("albuns"),
        outras_fotos=outras
    )


@app.route("/dashboard")
def dashboard():
    if not esta_autenticado():
        return redirect(url_for("login"))

    fotos = dados.listar_fotos()
    total_kb = sum(float(f["tamanho_kb"] or 0) for f in fotos)

    return render_template(
        "dashboard.html",
        eu=obter_utilizador_atual(),
        notificacoes=dados.ler_csv("notificacoes")[:5],
        fotos=fotos,
        grafico_cat=graficos.grafico_categorias(fotos),
        grafico_fmt=graficos.grafico_formatos(fotos),
        total_kb=round(total_kb, 1)
    )


@app.route("/admin", methods=["GET", "POST"])
def admin():
    if session.get("role") != "admin":
        return redirect(url_for("galeria"))
    return render_template(
        "admin.html",
        eu=obter_utilizador_atual(),
        notificacoes=dados.ler_csv("notificacoes")[:5],
        tab="utilizadores",
        utilizadores=dados.ler_csv("users"),
        categorias=dados.ler_csv("categorias"),
        historico=dados.ler_csv("notificacoes")
    )


if __name__ == "__main__":
    dados.garantir_ficheiros()
    app.run(debug=True)