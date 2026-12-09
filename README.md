# Lumina Lab

Gestor e laboratório web de fotografias, feito em **Python + Flask**, com **Pillow** para o processamento de imagem e **Matplotlib** para as estatísticas. Não usa base de dados: os dados ficam em ficheiros `.csv` na pasta `dados/` e as imagens em `static/uploads/`.

---

## 1. Instalação e execução (VS Code)

Requer **Python 3.10 ou superior**, porque o código usa `match-case`.

```bash
# 1. Abrir a pasta lumina_lab no VS Code e abrir um terminal (Ctrl + `)

# 2. Criar e ativar um ambiente virtual
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

# 3. Instalar as bibliotecas externas
pip install flask pillow matplotlib
#   (ou: pip install -r requirements.txt)

# 4. Arrancar o servidor
python app.py
```

Abrir **http://127.0.0.1:5000** no browser.

### Contas de teste (em `dados/users.csv`)

| Perfil | Email | Palavra-passe |
|---|---|---|
| Administrador | admin@lumina.pt | admin123 |
| Utilizador | marta@lumina.pt | marta123 |
| Visitante | botão "Entrar como visitante" | — |

---

## 2. Bibliotecas externas e justificação

| Biblioteca | Para quê | Porque não chega a biblioteca padrão |
|---|---|---|
| **Flask** | Servidor web, rotas, templates Jinja2, sessões | O Python não traz um framework web com templates e sessões |
| **Pillow (PIL)** | Abrir, filtrar, rodar, recortar, redimensionar, colar e sobrepor imagens | O Python não sabe ler nem editar JPG/PNG |
| **Matplotlib** | Gráfico de barras e gráfico circular exportados para PNG | O Python não tem gráficos |

O `csv`, o `os` e o `datetime` são da biblioteca padrão e não precisam de instalação.

---

## 3. Estrutura do projeto

```
lumina_lab/
├── app.py              # Flask: rotas, sessões e permissões (Visitante / User / Admin)
├── gestao_dados.py     # CSV: utilizadores, fotos, categorias, álbuns, notas, notificações,
│                       #      pesquisa, filtros e ordenação
├── editor_imagem.py    # Pillow: filtros, transformações, colagem, sobreposição, sugestões
├── graficos.py         # Matplotlib: gráficos guardados em static/charts/
├── requirements.txt
├── dados/
│   ├── users.csv          id, nome, email, password, role, ativo
│   ├── categorias.csv     id, nome, descricao
│   ├── albuns.csv         id, nome, autor_email, data_criacao
│   ├── fotos.csv          id, ficheiro, nome, formato, largura, altura, tamanho_kb,
│   │                      categorias, albuns, autor_email, data
│   ├── notas.csv          id, id_foto, autor_email, texto, data
│   └── notificacoes.csv   id, mensagem, tipo, data
├── templates/
│   ├── login.html         Ecrã 1
│   ├── galeria.html       Ecrã 2
│   ├── detalhe_foto.html  Ecrã 3
│   ├── dashboard.html     Ecrã 4
│   └── admin.html         Ecrã 5
└── static/
    ├── style.css
    ├── uploads/           imagens (inclui 3 fotos de exemplo)
    └── charts/            gráficos gerados
```

### Regras de dados que todos devem seguir

- **Uma linha do CSV corresponde a um dicionário.** Uma tabela inteira é uma lista de dicionários. Lê-se com `ler_csv("fotos")` e grava-se com `escrever_csv("fotos", lista)`.
- **Várias categorias ou álbuns por foto** ficam numa só coluna, separados por `;`, por exemplo `Natureza;Praia`. Usar sempre `texto_para_lista()` e `lista_para_texto()`, que fazem `split(";")` e `";".join()`.
- **Datas** no formato `AAAA-MM-DD HH:MM` (`data_atual()`). Assim, ordenar pelo texto também ordena por data.
- **Booleanos**: a coluna `ativo` guarda `sim` ou `nao`.
- **Tipo de notificação**: `auto` (gerada pelo sistema) ou `admin` (aviso global).
- **Original preservado (FN13)**: qualquer edição grava um **ficheiro novo** através de `editor_imagem.guardar()`.
- **Erros**: os CSV e as imagens são lidos sempre dentro de `try/except`, para o servidor não ir abaixo.

---

## 4. O que o esqueleto já inclui

**Já funciona (`[FEITO]`):**
- **Servidor:** todas as rotas com GET/POST, a sessão e os perfis. Os decoradores `login_obrigatorio` e `admin_obrigatorio` controlam o acesso, e as mensagens `flash` estão em todas as páginas.
- **Contas (FN1, FN2):** registo, login, logout e a entrada como visitante.
- **CSV:** leitura e escrita genéricas, próximo id, procura por id, e criação automática dos CSV em falta.
- **Galeria (FN3, FN6, FN18):**
  - upload do ficheiro físico, com validação da extensão e limite de 20 MB;
  - pesquisa por nome, filtro por categoria e ordenação por nome, data ou tamanho, com `sorted` e `lambda`;
  - centro de notificações na barra de navegação (listar e criar).
- **Notas:** listar as notas de uma foto.
- **Pillow:** `ler_propriedades()`, o filtro **Preto e Branco** (exemplo completo para copiar o padrão) e o despacho das operações com `match-case`.
- **Matplotlib:** o gráfico de **barras por categoria**, também como exemplo completo.
- **Páginas:** os 5 templates HTML com os formulários todos ligados, e o `style.css` com a paleta do protótipo.
- **Dados de exemplo:** 2 utilizadores, 6 categorias, 1 álbum, 3 fotos, 1 nota e 2 notificações.

**Falta fazer (`[TODO]`):** cada função por fazer já tem o nome, os parâmetros, uma docstring com os passos e um `return` provisório, por isso a app corre sem erros mesmo com as funções incompletas. Para encontrar todas, pesquisar por **`TODO`** no VS Code (Ctrl+Shift+F).

---

## 5. Checklist dos requisitos e divisão do trabalho

**Pessoa A — Dados, contas, galeria e administração**
**Pessoa B — Laboratório de imagem, estatísticas, notas e recomendações**

| FN | Requisito | Ficheiro / função | Estado | Quem |
|---|---|---|---|---|
| FN1 | Registo | `gestao_dados.registar_utilizador` | ✅ Feito | — |
| FN2 | Login / Logout | `gestao_dados.autenticar`, `app.login/logout` | ✅ Feito | — |
| FN3 | Upload de fotos | `gestao_dados.registar_foto` | ⬜ TODO | A |
| FN4 | Visualização | `galeria.html`, `detalhe_foto.html` | ✅ Feito | — |
| FN5 | Eliminação (CSV + ficheiro) | `gestao_dados.eliminar_foto` | ⬜ TODO | A |
| FN6 | Pesquisa, filtro, ordenação, propriedades | `pesquisar_fotos`, `filtrar_por_categoria`, `ordenar_fotos` | ✅ Feito | — |
| FN7 | Criar/eliminar álbuns sem apagar fotos | `criar_album`, `eliminar_album`, `filtrar_por_album` | ⬜ TODO | A |
| FN8 | Foto em vários álbuns | `associar`, `desassociar` (coluna `albuns`) | ⬜ TODO | A |
| FN9 | Foto em várias categorias | `associar`, `desassociar` (coluna `categorias`) | ⬜ TODO | A |
| FN10 | Filtros P&B, Sépia, Negativo | `editor_imagem.filtro_*` | 🟨 P&B feito | B |
| FN11 | Rodar, Recortar, Redimensionar | `rodar`, `recortar`, `redimensionar` | ⬜ TODO | B |
| FN12 | Colagem (2+) e Sobreposição (2) | `colagem`, `sobreposicao` | ⬜ TODO | B |
| FN13 | Guardar sempre como novo ficheiro | `guardar()` + registar no CSV (`app.detalhe_foto`, `app.colagem`) | 🟨 Ficheiro sim, CSV falta | B |
| FN14 | Gráficos (categoria, formato) | `graficos.grafico_formatos`, `contar_por_formato` | 🟨 Barras feito | B |
| FN15 | Tabela completa de imagens | `dashboard.html` | ✅ Feito | — |
| FN16 | Notas: adicionar, consultar, eliminar | `adicionar_nota`, `eliminar_nota` | 🟨 Consultar feito | B |
| FN17 | Recomendações e sugestões de colagem | `recomendar_relacionadas`, `sugerir_colagens` | ⬜ TODO | B |
| FN18 | Centro de notificações automáticas | `criar_notificacao` + chamar em `criar_album`/upload | 🟨 Base feita | A |
| FN19 | Bloquear/desbloquear utilizadores | `alternar_bloqueio` | ⬜ TODO | A |
| FN20 | Gerir categorias + avisos globais | `criar_categoria`, `eliminar_categoria` | 🟨 Avisos feitos | A |

**Partes partilhadas:** `app.py` e o `style.css`. Cada pessoa só mexe nas rotas da sua área. Antes de alterar uma função do outro, combinem primeiro.

**Ordem sugerida**
1. **A:** `registar_foto`, porque sem ela as fotos novas não aparecem e o B precisa dela para o FN13. Depois `eliminar_foto`, `associar`/`desassociar`, os álbuns, o admin e as notificações automáticas.
2. **B:** primeiro os filtros e as transformações, copiando o padrão do `filtro_pb`. Depois a colagem e a sobreposição, os gráficos, as notas e, no fim, as recomendações e sugestões.

---

## 6. Correspondência com a matéria das aulas

| Tema | Onde aparece |
|---|---|
| M01.1–M01.3 Condicionais e ciclos | `if/elif` nas rotas, `match-case` em `aplicar_operacao` e no `admin`, ciclos `for` nas listas de fotos |
| M01.4 Strings | `split(";")`, `";".join()`, `.lower()`, `.strip()`, `in` na pesquisa e na validação de extensões |
| M01.5 Funções | Todas as funções têm docstring, parâmetros por omissão e `return` explícito |
| M01.6 Exceções | `try/except` com `FileNotFoundError`, `IOError` e `ValueError` nos CSV, uploads e Pillow |
| M02.3 Listas de dicionários | Todos os dados em memória; list comprehensions nos filtros; `sorted(key=lambda)` |
| M02.4–M02.5 CSV e `os` | `csv.DictReader/DictWriter`, `os.path.join`, `getsize`, `exists`, `remove` |
| M03.1 Pillow | `Image.open/new`, `resize`, `rotate`, `crop`, `convert("L")`, `ImageOps.invert`, `paste`, `Image.blend` |
| M03.1 Matplotlib | `plt.bar`, `plt.pie`, `savefig` em `static/charts/` |
| M4.1 Flask | `@app.route` com GET/POST, `render_template`, Jinja2, `redirect(url_for())`, `session` |

---

## 7. Notas para o grupo

- As palavras-passe ficam em texto simples para simplificar. Como melhoria, podem usar `werkzeug.security.generate_password_hash`, que já vem com o Flask.
- Mudem a `app.secret_key` em `app.py` antes de entregar.
- Se usarem Git, criem um ramo por pessoa (`pessoa-a`, `pessoa-b`) e juntem depois.
- **Declaração de uso de IA:** este esqueleto foi gerado com a ajuda do Claude (Anthropic). Se a unidade curricular pedir essa declaração, incluam-na na entrega.
