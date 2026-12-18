"""Atualiza o cartão público de contribuições do perfil.

O workflow fornece ``GITHUB_TOKEN`` e executa este script diariamente ou sob
demanda. O login consultado vem de ``profile.json``; assim, a configuração do
perfil não fica duplicada no código. ``--placeholder`` existe para testes e
para visualizar o layout sem uma chamada à API.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from collections.abc import Mapping
from datetime import date
from typing import Any

from build_profile import (  # type: ignore[import-not-found]
    GLYPH_PATH,
    OUTPUT_DIR,
    PROFILE_PATH,
    SvgRenderer,
    load_glyph_catalog,
    load_profile,
)

GRAPHQL_ENDPOINT = 'https://api.github.com/graphql'
GRAPHQL_QUERY = (
    'query($login:String!){user(login:$login){contributionsCollection{'
    'contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}'
)


def render_placeholder(renderer: SvgRenderer) -> None:
    """Gera um cartão estático para validar o layout sem credenciais."""

    body = renderer.surface(880, 120)
    body += renderer.text('GitHub activity', 24, 32, 16, '#aaa')
    body += renderer.text(
        'Calendar updates daily via GitHub Actions.',
        24,
        75,
        18,
        '#ddd',
        830,
    )
    renderer.write(
        'contributions.svg',
        renderer.svg('GitHub activity · updates via GitHub Actions', 880, 120, body),
    )


def fetch_calendar(token: str, login: str) -> Mapping[str, Any]:
    """Consulta o calendário GraphQL e retorna dados ou um erro acionável."""

    request_body = json.dumps({'query': GRAPHQL_QUERY, 'variables': {'login': login}}).encode(
        'utf-8'
    )
    request = urllib.request.Request(
        GRAPHQL_ENDPOINT,
        data=request_body,
        headers={
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json',
            'User-Agent': 'profile-activity',
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=40) as response:
            payload = json.load(response)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f'GitHub GraphQL retornou HTTP {exc.code}') from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f'Não foi possível acessar o GitHub: {exc.reason}') from exc
    except TimeoutError as exc:
        raise RuntimeError('A consulta ao GitHub excedeu 40 segundos') from exc

    if payload.get('errors'):
        raise RuntimeError(f'GitHub GraphQL retornou erros: {payload["errors"]}')
    try:
        calendar = payload['data']['user']['contributionsCollection']['contributionCalendar']
    except (KeyError, TypeError) as exc:
        raise RuntimeError(f'Resposta inesperada do GitHub para o usuário {login}') from exc
    return calendar


def render_calendar(renderer: SvgRenderer, calendar: Mapping[str, Any]) -> None:
    """Converte os dias retornados pela API em um SVG compatível com o Bento."""

    try:
        total = int(calendar['totalContributions'])
        weeks = calendar['weeks']
    except (KeyError, TypeError, ValueError) as exc:
        raise RuntimeError('Calendário recebido do GitHub está incompleto') from exc

    width, height = 880, 240
    body = renderer.surface(width, height)
    body += renderer.text('~/contributions', 24, 30, 14, '#aaa')
    body += '<path d="M1 46H879" stroke="#262626"/>'
    body += renderer.text(f'{total:,} contributions in the last year', 24, 76, 17, '#eee', 830)
    colors = ['#202020', '#484848', '#747474', '#aaa', '#eee']
    cell = min(14, 790 / max(1, len(weeks)) - 2)
    for week_index, week in enumerate(weeks):
        for day in week['contributionDays']:
            day_date = date.fromisoformat(day['date'])
            row = (day_date.weekday() + 1) % 7
            count = int(day['contributionCount'])
            level = (
                0 if count == 0 else 1 if count < 3 else 2 if count < 6 else 3 if count < 10 else 4
            )
            x = 64 + week_index * (cell + 2)
            y = 94 + row * (cell + 2)
            body += (
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell:.1f}" height="{cell:.1f}" '
                f'rx="2" fill="{colors[level]}"><title>{day["date"]}: {count}</title></rect>'
            )
    body += renderer.text(f'Updated {date.today().isoformat()}', 24, 226, 13, '#999')
    renderer.write(
        'contributions.svg',
        renderer.svg(f'{total} GitHub contributions in the last year', width, height, body),
    )


def main(argv: list[str] | None = None) -> None:
    """Executa placeholder ou atualização autenticada conforme o argumento."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        '--placeholder', action='store_true', help='gera um calendário estático local'
    )
    args = parser.parse_args(argv)
    renderer = SvgRenderer(load_glyph_catalog(GLYPH_PATH), OUTPUT_DIR)
    if args.placeholder:
        render_placeholder(renderer)
        return

    token = os.environ.get('GITHUB_TOKEN')
    if not token:
        raise SystemExit('Erro: defina GITHUB_TOKEN ou use --placeholder para uma prévia local.')
    try:
        profile = load_profile(PROFILE_PATH)
        calendar = fetch_calendar(token, profile['profile']['login'])
        render_calendar(renderer, calendar)
    except (RuntimeError, ValueError) as exc:
        raise SystemExit(f'Erro ao atualizar contribuições: {exc}') from exc


if __name__ == '__main__':
    main(sys.argv[1:])
