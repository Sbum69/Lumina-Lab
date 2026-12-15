# Lumina Lab

Projeto de gestão e edição de imagens desenvolvido em Python.

## Funcionalidades

- Leitura das propriedades das imagens
- Conversão para preto e branco
- Filtro negativo
- Filtro sépia
- Rotação
- Redimensionamento
- Recorte
- Guardar novas versões sem substituir o original

## Tecnologias

- Python
- Pillow (PIL)

## Estrutura

- `editor_imagem.py`: funções de processamento de imagens
- `static/uploads`: imagens enviadas e editadas
- `dados`: ficheiros CSV do projeto
- `templates`: páginas HTML
- `static`: estilos e recursos estáticos

## Instalação

```bash
python -m venv .venv
.venv\Scripts\activate
pip install pillow