"""
app.py — Servidor Web Flask do Lumina Lab
Liga os templates HTML aos módulos gestao_dados.py, editor_imagem.py e graficos.py.
"""

import os
from flask import Flask, render_template, request, redirect, url_for, session
from werkzeug.utils import secure_filename # Para guardar ficheiros com nomes seguros

import gestao_dados as dados
import editor_imagem as editor
import graficos

app = Flask(__name__)
app.secret_key = "lumina-lab-grupo-12"


# ---------------------------------------------------------------------------
# Funções auxiliares de sessão
# ---------------------------------------------------------------------------

def obter_utilizador_atual():
    """Devolve um dicionário com os dados de quem está ligado agora."""
    return {
        "nome": session.get("nome", "Visitante"),
        "email": session.get("email"),
        "role": session.get("role", "visitante"),
    }


def esta_autenticado():
    """Devolve True se for 'user' ou 'admin', e False se for 'visitante'."""
    return session.get("role") in ("user", "admin")


# ---------------------------------------------------------------------------
# 1. Login e Logout (Ecrã 1)
# ---------------------------------------------------------------------------

@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():
    """Permite entrar como utilizador/admin ou como visitante."""
    erro = ""
    if request.method == "POST":
        acao = request.form.get("acao")

        if acao == "visitante":
            session.clear()
            session["role"] = "visitante"
            return redirect(url_for("galeria"))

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
    """Termina a sessão."""
    session.clear()
    return redirect(url_for("login"))


# ---------------------------------------------------------------------------
# 2. Galeria Principal e Upload (Ecrã 2)
# ---------------------------------------------------------------------------

@app.route("/galeria")
def galeria():
    """Mostra todas as fotos registadas no CSV."""
    fotos = dados.listar_fotos()
    eu = obter_utilizador_atual()
    filtros = {"q": "", "categoria": "Todas", "album": "", "ordem": "data", "dir": "desc"}

    return render_template(
        "galeria.html",
        eu=eu,
        notificacoes=[],
        fotos=fotos,
        categorias=dados.ler_csv("categorias"),
        albuns=[],
        sugestoes=[],
        filtros=filtros
    )


@app.route("/upload", methods=["POST"])
def upload():
    """Guarda uma nova fotografia em static/uploads/ e regista no fotos.csv."""
    if not esta_autenticado():
        return redirect(url_for("login"))

    ficheiro = request.files.get("foto")
    if ficheiro and ficheiro.filename != "" and dados.extensao_valida(ficheiro.filename):
        nome_seguro = secure_filename(ficheiro.filename)
        ficheiro.save(os.path.join(dados.PASTA_UPLOADS, nome_seguro))
        titulo = request.form.get("nome") or nome_seguro
        categorias = request.form.getlist("categorias")
        dados.registar_foto(nome_seguro, titulo, session["email"], categorias)

    return redirect(url_for("galeria"))


# ---------------------------------------------------------------------------
# 3. Detalhe da Foto e Estúdio Pillow (Ecrã 3 — A TUA PARTE B)
# ---------------------------------------------------------------------------

@app.route("/foto/<int:id_foto>", methods=["GET", "POST"])
def detalhe_foto(id_foto):
    """Abre uma foto individual e permite aplicar os filtros/edições Pillow."""
    foto = dados.procurar_por_id("fotos", id_foto)
    if foto is None:
        return redirect(url_for("galeria"))

    foto["lista_categorias"] = dados.texto_para_lista(foto["categorias"])
    foto["lista_albuns"] = dados.texto_para_lista(foto["albuns"])

    if request.method == "POST" and esta_autenticado():
        acao = request.form.get("acao")

        if acao == "editar":
            operacao = request.form.get("operacao")
            # Chama a tua função do editor_imagem.py
            novo_ficheiro = editor.aplicar_operacao(operacao, foto["ficheiro"], request.form)

            # Passo 12 (FN13): Regista a edição como uma foto nova no CSV
            if novo_ficheiro is not None:
                novo_titulo = f"{foto['nome']} ({operacao})"
                dados.registar_foto(novo_ficheiro, novo_titulo, session["email"], foto["lista_categorias"])

        return redirect(url_for("detalhe_foto", id_foto=id_foto))

    outras = [f for f in dados.listar_fotos() if f["id"] != str(id_foto)]
    return render_template(
        "detalhe_foto.html",
        eu=obter_utilizador_atual(),
        notificacoes=[],
        foto=foto,
        notas=[],
        relacionadas=[],
        categorias=dados.ler_csv("categorias"),
        albuns=[],
        outras_fotos=outras
    )


# ---------------------------------------------------------------------------
# 4. Dashboard de Estatísticas (Ecrã 4 — Passo 13)
# ---------------------------------------------------------------------------

@app.route("/dashboard")
def dashboard():
    """Mostra os gráficos Matplotlib e a tabela de fotos."""
    if not esta_autenticado():
        return redirect(url_for("login"))

    fotos = dados.listar_fotos()
    total_kb = sum(float(f["tamanho_kb"] or 0) for f in fotos)

    return render_template(
        "dashboard.html",
        eu=obter_utilizador_atual(),
        notificacoes=[],
        fotos=fotos,
        grafico_cat=graficos.grafico_categorias(fotos),
        grafico_fmt=graficos.grafico_formatos(fotos),
        total_kb=round(total_kb, 1)
    )


if __name__ == "__main__":
    dados.garantir_ficheiros()
    app.run(debug=True)