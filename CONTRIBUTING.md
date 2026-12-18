# Personalizar e publicar o perfil

O perfil é gerado a partir de dados centralizados e não exige dependências de
produção. O único pacote de desenvolvimento recomendado é o Ruff.

## Clonar e instalar

Windows PowerShell:

```powershell
git clone https://github.com/EduardoVitorInocencio/EduardoVitorInocencio.git
cd EduardoVitorInocencio
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install ruff
```

Linux/macOS:

```bash
git clone https://github.com/EduardoVitorInocencio/EduardoVitorInocencio.git
cd EduardoVitorInocencio
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install ruff
```

O gerador também funciona sem instalar Ruff: basta ter Python 3.10 ou superior.

## Editar os dados

Altere `.github/scripts/profile.json`:

- `profile` contém nome, cargo, localização, login, hero e os quatro contatos;
  use `url: null` quando um botão não tiver link.
- `projects` contém `slug`, título, descrição, stack, status e URL. O `slug`
  vira o nome do SVG e deve ser único.
- `stack` é uma lista de pares `[categoria, tecnologias]`. A última categoria
  ocupa a largura total para manter os métodos legíveis.
- `tracks` contém título, artista, álbum, capa `data:` e link individual.

Para usar este repositório como modelo, substitua os valores existentes por
dados fictícios ou pelos seus próprios dados. Não coloque tokens, senhas ou
caminhos absolutos no JSON. Para trocar uma capa, substitua apenas a string
`art` por uma nova imagem embutida e confirme os direitos de distribuição.

## Gerar e conferir

Windows:

```powershell
.\.venv\Scripts\python.exe .github\scripts\build_profile.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
ruff check .
ruff format --check .
```

Linux/macOS:

```bash
python3 .github/scripts/build_profile.py
python3 -m unittest discover -s tests -v
ruff check .
ruff format --check .
```

O gerador valida o JSON antes de escrever os SVGs. Para pré-visualizar o
cartão de atividade sem token, execute:

```bash
python3 .github/scripts/activity.py --placeholder
```

O preview definitivo deve ser conferido no GitHub em tema claro e escuro, pois
o fundo fora dos SVGs é controlado pelo tema da página. Confira também os
links, a distribuição horizontal dos contatos e os espaços transparentes entre
os cartões.

## Calendário e commits

O workflow `.github/workflows/activity.yml` continua sendo a fonte da
atualização do calendário. No GitHub Actions, `GITHUB_TOKEN` é fornecido pelo
próprio workflow; nunca grave esse valor no repositório.

Antes do commit, valide XML e ativos protegidos:

```bash
python3 -c "import xml.etree.ElementTree as ET; from pathlib import Path; [ET.parse(p) for p in Path('src/ascii').glob('*.svg')]; print('SVG XML válido')"
git diff -- src/ascii/hero.svg src/ascii/btn-portfolio.svg src/ascii/btn-linkedin.svg src/ascii/btn-email.svg src/ascii/btn-medium.svg
git diff --check
```

Separe commits semânticos por escopo, não faça force push e não publique sem
autorização do responsável pelo repositório.
