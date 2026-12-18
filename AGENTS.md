# Guia de manutenção do perfil

## Objetivo

Este repositório publica o perfil de `EduardoVitorInocencio` no GitHub. O
README é parcialmente gerado: a capa, os quatro botões de contato, a grade
Bento, o calendário de contribuições e os links devem continuar funcionando
em temas claro e escuro.

## Estrutura

```text
.
├── README.md                         # perfil publicado; saída do gerador
├── CONTRIBUTING.md                   # guia para clonar e personalizar
├── pyproject.toml                    # configuração do Ruff
├── .github/
│   ├── scripts/
│   │   ├── profile.json              # única fonte dos dados do perfil
│   │   ├── build_profile.py          # gera SVGs Bento e README
│   │   ├── activity.py               # atualiza o calendário via GraphQL
│   │   ├── hero-contact.html         # snapshot do cabeçalho atual
│   │   └── geist-pixel-glyphs.json   # contornos locais, sem fonte externa
│   └── workflows/activity.yml        # atualização agendada do calendário
├── src/ascii/                        # ativos SVG gerados e ativos preservados
└── tests/                            # validações da configuração e determinismo
```

## Fonte de dados e arquivos gerados

- Edite `.github/scripts/profile.json` para nome, localização, contatos,
  projetos, tecnologias e músicas. As capas estão embutidas como `data:` URI
  para que o perfil não dependa de um servidor externo.
- `build_profile.py` gera os SVGs Bento abaixo da capa e reescreve
  `README.md` e `hero-contact.html` a partir da configuração.
- `activity.py` gera apenas `src/ascii/contributions.svg` quando recebe
  `GITHUB_TOKEN`; o workflow existente faz essa atualização diariamente.
- Geist Pixel é distribuída por contornos em `geist-pixel-glyphs.json`, sob a
  SIL Open Font License. Consulte `src/ascii/OFL.txt` antes de redistribuir ou
  substituir esse recurso.

## Cuidados obrigatórios

- Não edite nem gere novamente `hero.svg`, `btn-portfolio.svg`,
  `btn-linkedin.svg`, `btn-email.svg` ou `btn-medium.svg`. O gerador verifica
  que esses arquivos existem e nunca escreve neles.
- Preserve a ordem horizontal, as dimensões e os links dos quatro contatos.
- Não substitua `contributions.svg` durante uma atualização de layout; ele é
  mantido pelo workflow e representa dados recentes.
- Use caminhos relativos no README, não inclua credenciais e não espalhe dados
  pessoais pelos scripts.

## Convenções

Os scripts usam Python 3.10 ou superior, biblioteca padrão, `pathlib`, funções
focadas, tipos úteis e mensagens de erro acionáveis. Comentários devem explicar
decisões de layout, segurança de dados ou trechos não óbvios; não comente cada
linha nem edite SVG gerado apenas para inserir comentários.

Antes de abrir uma alteração, execute o gerador, os testes e as verificações
do Ruff descritas em `CONTRIBUTING.md`. Confira o diff dos cinco ativos
protegidos antes de criar o commit.
