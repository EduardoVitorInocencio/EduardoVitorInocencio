"""Gera os SVGs e o README do perfil Bento.

O script usa apenas a biblioteca padrão do Python. Os dados editáveis ficam em
``profile.json`` e os contornos locais da Geist Pixel ficam em
``geist-pixel-glyphs.json``. A hero, os quatro botões de contato e o calendário
de contribuições não são recriados por este gerador.

Uso a partir da raiz do repositório::

    python3 .github/scripts/build_profile.py
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT_DIR = SCRIPT_DIR.parents[1]
OUTPUT_DIR = ROOT_DIR / 'src' / 'ascii'
PROFILE_PATH = SCRIPT_DIR / 'profile.json'
GLYPH_PATH = SCRIPT_DIR / 'geist-pixel-glyphs.json'
CARD_BACKGROUND = '#0a0a0a'
PROTECTED_ASSETS = (
    'hero.svg',
    'btn-portfolio.svg',
    'btn-linkedin.svg',
    'btn-email.svg',
    'btn-medium.svg',
)

Profile = dict[str, Any]


@dataclass(frozen=True)
class GlyphCatalog:
    """Contornos necessários para desenhar texto sem depender de fonte externa."""

    units: int
    glyphs: dict[str, tuple[int, str]]


def load_json(path: Path) -> Any:
    """Lê JSON e transforma erros de arquivo em mensagens úteis para adaptação."""

    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except FileNotFoundError as exc:
        raise ValueError(f'Arquivo de configuração não encontrado: {path}') from exc
    except OSError as exc:
        raise ValueError(f'Não foi possível ler {path}: {exc}') from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f'JSON inválido em {path} na linha {exc.lineno}: {exc.msg}') from exc


def load_glyph_catalog(path: Path = GLYPH_PATH) -> GlyphCatalog:
    """Carrega o catálogo de glifos e verifica a entrada usada como fallback."""

    raw = load_json(path)
    try:
        units = int(raw['units'])
        glyphs = {
            character: (int(values[0]), str(values[1]))
            for character, values in raw['glyphs'].items()
        }
    except (KeyError, TypeError, ValueError, IndexError) as exc:
        raise ValueError(f'Catálogo de glifos inválido em {path}') from exc
    if units <= 0 or '?' not in glyphs:
        raise ValueError(f'Catálogo de glifos inválido em {path}: units e ? são obrigatórios')
    return GlyphCatalog(units=units, glyphs=glyphs)


def _require_text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'profile.json: {field} deve ser um texto não vazio')
    return value


def _validate_url(
    value: Any,
    field: str,
    allow_empty: bool = False,
    schemes: set[str] | None = None,
) -> None:
    if value is None and allow_empty:
        return
    if not isinstance(value, str):
        raise ValueError(f'profile.json: {field} deve ser uma URL HTTPS ou nula')
    parsed = urlparse(value)
    allowed_schemes = schemes or {'http', 'https'}
    has_target = bool(parsed.netloc) or parsed.scheme == 'mailto'
    if parsed.scheme not in allowed_schemes or not has_target:
        allowed = '/'.join(sorted(allowed_schemes))
        raise ValueError(f'profile.json: {field} deve usar um esquema válido ({allowed})')


def validate_profile(data: Any) -> Profile:
    """Valida a configuração antes de escrever qualquer arquivo gerado."""

    if not isinstance(data, dict):
        raise ValueError('profile.json deve conter um objeto JSON na raiz')

    identity = data.get('profile')
    if not isinstance(identity, dict):
        raise ValueError('profile.json: a seção profile é obrigatória')
    for field in ('name', 'role', 'location', 'login'):
        _require_text(identity.get(field), f'profile.{field}')

    hero = identity.get('hero')
    if not isinstance(hero, dict):
        raise ValueError('profile.json: profile.hero é obrigatório')
    for field in ('asset', 'alt'):
        _require_text(hero.get(field), f'profile.hero.{field}')
    if hero['asset'] != 'hero.svg':
        raise ValueError('profile.json: profile.hero.asset deve permanecer como hero.svg')

    contacts = identity.get('contacts')
    if not isinstance(contacts, list) or len(contacts) != 4:
        raise ValueError('profile.json: profile.contacts deve conter os quatro botões')
    seen_assets: set[str] = set()
    for index, contact in enumerate(contacts, 1):
        if not isinstance(contact, dict):
            raise ValueError(f'profile.contacts[{index}] deve ser um objeto')
        asset = _require_text(contact.get('asset'), f'profile.contacts[{index}].asset')
        if asset in seen_assets:
            raise ValueError(f'profile.contacts: ativo repetido: {asset}')
        seen_assets.add(asset)
        _require_text(contact.get('alt'), f'profile.contacts[{index}].alt')
        _validate_url(
            contact.get('url'),
            f'profile.contacts[{index}].url',
            allow_empty=True,
            schemes={'http', 'https', 'mailto'},
        )
    contact_assets = tuple(contact['asset'] for contact in contacts)
    if contact_assets != PROTECTED_ASSETS[1:]:
        raise ValueError(
            'profile.json: mantenha os quatro contatos na ordem e com os ativos originais'
        )

    projects = data.get('projects')
    if not isinstance(projects, list) or not projects:
        raise ValueError('profile.json: projects deve conter pelo menos um projeto')
    seen_slugs: set[str] = set()
    for index, project in enumerate(projects, 1):
        if not isinstance(project, dict):
            raise ValueError(f'projects[{index}] deve ser um objeto')
        for field in ('index', 'slug', 'title', 'description', 'stack', 'status'):
            _require_text(project.get(field), f'projects[{index}].{field}')
        slug = project['slug']
        if slug in seen_slugs:
            raise ValueError(f'projects: slug repetido: {slug}')
        seen_slugs.add(slug)
        _validate_url(project.get('url'), f'projects[{index}].url')

    stack = data.get('stack')
    if not isinstance(stack, list) or not stack:
        raise ValueError('profile.json: stack deve conter pelo menos uma categoria')
    for index, row in enumerate(stack, 1):
        if not isinstance(row, list) or len(row) != 2:
            raise ValueError(f'stack[{index}] deve ser uma lista [categoria, tecnologias]')
        _require_text(row[0], f'stack[{index}][0]')
        _require_text(row[1], f'stack[{index}][1]')

    tracks = data.get('tracks')
    if not isinstance(tracks, list) or not tracks:
        raise ValueError('profile.json: tracks deve conter pelo menos uma música')
    for index, track in enumerate(tracks, 1):
        if not isinstance(track, dict):
            raise ValueError(f'tracks[{index}] deve ser um objeto')
        for field in ('title', 'artist', 'album', 'art'):
            _require_text(track.get(field), f'tracks[{index}].{field}')
        _validate_url(track.get('url'), f'tracks[{index}].url')

    return data


def load_profile(path: Path = PROFILE_PATH) -> Profile:
    """Carrega e valida os dados centralizados do perfil."""

    return validate_profile(load_json(path))


def ensure_protected_assets(root_dir: Path) -> None:
    """Interrompe a geração se um ativo visual obrigatório tiver sido removido."""

    missing = [
        name for name in PROTECTED_ASSETS if not (root_dir / 'src' / 'ascii' / name).is_file()
    ]
    if missing:
        names = ', '.join(missing)
        raise ValueError(f'Ativos protegidos ausentes em src/ascii: {names}')


class SvgRenderer:
    """Renderiza texto e cartões usando os contornos Geist Pixel locais."""

    def __init__(self, glyphs: GlyphCatalog, output_dir: Path = OUTPUT_DIR) -> None:
        self.glyphs = glyphs
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def measure(self, text: str, size: float) -> float:
        """Calcula a largura de um texto no espaço de unidades do catálogo."""

        return (
            sum(self.glyphs.glyphs.get(character, self.glyphs.glyphs['?'])[0] for character in text)
            * size
            / self.glyphs.units
        )

    def text(
        self,
        value: str,
        x: float,
        y: float,
        size: float = 16,
        color: str = '#ddd',
        max_width: float | None = None,
    ) -> str:
        """Desenha texto como usos de paths; caracteres sem glifo usam ``?``."""

        text = str(value)
        if max_width and self.measure(text, size) > max_width:
            size *= max_width / self.measure(text, size)
        scale = size / self.glyphs.units
        position = 0
        parts: list[str] = []
        for character in text:
            character = character if character in self.glyphs.glyphs else '?'
            width, path = self.glyphs.glyphs[character]
            if path:
                parts.append(
                    f'<use href="#g{ord(character)}" transform="translate({position} 0)"/>'
                )
            position += width
        glyph_markup = ''.join(parts)
        return (
            f'<g fill="{color}" transform="translate({x} {y}) scale({scale:.6f} {-scale:.6f})">'
            f'{glyph_markup}</g>'
        )

    def svg(self, label: str, width: int, height: int, body: str) -> str:
        """Monta um SVG autocontido com apenas os glifos realmente utilizados."""

        codes = sorted({int(number) for number in re.findall(r'href="#g(\d+)"', body)})
        definitions = ''.join(
            f'<path id="g{number}" d="{self.glyphs.glyphs[chr(number)][1]}"/>' for number in codes
        )
        title = escape(str(label), quote=True)
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title">'
            f'<title id="title">{title}</title><defs>{definitions}</defs>{body}</svg>\n'
        )

    def write(self, name: str, content: str) -> None:
        """Escreve um ativo gerado em UTF-8."""

        (self.output_dir / name).write_text(content, encoding='utf-8')

    def surface(self, width: int, height: int) -> str:
        """Cria somente a superfície do cartão; o canvas permanece transparente."""

        return (
            f'<rect x="4.5" y="4.5" width="{width - 9}" height="{height - 9}" rx="14" '
            f'fill="{CARD_BACKGROUND}" stroke="#333"/>'
        )

    def wrap(self, text: str, size: float, width: float) -> list[str]:
        """Quebra texto por palavras para manter a leitura nos cartões."""

        lines: list[str] = []
        line = ''
        for word in text.split():
            trial = (line + ' ' + word).strip()
            if line and self.measure(trial, size) > width:
                lines.append(line)
                line = word
            else:
                line = trial
        if line:
            lines.append(line)
        return lines


def render_heading(renderer: SvgRenderer, name: str, label: str, right: str) -> None:
    """Gera um título transparente, preservando o espaçamento do layout atual."""

    body = renderer.text(label, 12, 22, 16, '#bbb', 850)
    body += renderer.text(right, 730, 22, 11, '#888', 138)
    renderer.write(name + '.svg', renderer.svg(label, 880, 30, body))


def render_projects(renderer: SvgRenderer, projects: Sequence[Mapping[str, Any]]) -> None:
    """Gera os cartões de projetos em duas colunas."""

    for project in projects:
        body = renderer.surface(440, 164)
        body += renderer.text('PROJECT / ' + project['index'], 16, 28, 12, '#999')
        status = project['status']
        status_width = min(135, renderer.measure(status, 12) + 20)
        body += (
            f'<rect x="{424 - status_width:.1f}" y="13" width="{status_width:.1f}" '
            'height="23" rx="11" fill="#151515" stroke="#444"/>'
        )
        body += renderer.text(
            status, round(434 - status_width, 1), 29, 12, '#ddd', status_width - 15
        )
        body += '<path d="M16 42H424" stroke="#292929"/>'
        body += renderer.text(project['title'], 16, 72, 23, '#f1f1f1', 408)
        for index, line in enumerate(renderer.wrap(project['description'], 15, 400)[:2]):
            body += renderer.text(line, 16, 97 + 19 * index, 15, '#bbb', 405)
        body += '<path d="M16 128H424" stroke="#292929"/>'
        body += renderer.text(project['stack'], 16, 151, 13, '#aaa', 325)
        body += renderer.text('↗', 405, 152, 17, '#ddd')
        label = f'{project["title"]} · {status} · {project["description"]}'
        renderer.write(f'proj-{project["slug"]}.svg', renderer.svg(label, 440, 164, body))


def render_stack(renderer: SvgRenderer, rows: Sequence[Sequence[str]]) -> None:
    """Gera seis cartões de tecnologias e um cartão de métodos em largura total."""

    for index, (label, value) in enumerate(rows, 1):
        width = 880 if index == len(rows) else 440
        height = 116 if width == 880 else 126
        body = renderer.surface(width, height) + renderer.text(
            label, 16, 32, 17, '#eee', width - 32
        )
        body += f'<path d="M16 46H{width - 16}" stroke="#292929"/>'
        for line_index, line in enumerate(renderer.wrap(value, 15, width - 32)[:3]):
            body += renderer.text(line, 16, 73 + line_index * 24, 15, '#bbb', width - 32)
        renderer.write(
            f'stack-{index}.svg', renderer.svg(f'{label} · {value}', width, height, body)
        )


def render_music(renderer: SvgRenderer, tracks: Sequence[Mapping[str, Any]]) -> None:
    """Gera os três cartões musicais e mantém as capas embutidas na configuração."""

    for index, track in enumerate(tracks, 1):
        body = renderer.surface(293, 184)
        body += f'<image x="16" y="16" width="62" height="62" href="{track["art"]}"/>'
        body += renderer.text(f'TRACK / {index:02}', 90, 29, 11, '#999', 186)
        body += renderer.text(track['title'], 90, 51, 20, '#eee', 186)
        body += renderer.text(track['artist'], 90, 72, 13, '#bbb', 186)
        body += renderer.text(track['album'], 16, 100, 14, '#aaa', 261)
        body += '<path d="M16 110H277" stroke="#292929"/>'
        for bar_index in range(14):
            x = 17 + bar_index * 6
            bar_height = 5 + (bar_index * 17 + index * 11) % 23
            body += (
                f'<rect x="{x}" y="{143 - bar_height / 2:.1f}" width="3" height="{bar_height}" '
                f'rx="1" fill="#aaa"><animate attributeName="height" '
                f'values="{bar_height};{max(3, bar_height // 3)};{bar_height}" '
                f'dur="{0.9 + bar_index * 0.03:.2f}s" begin="-{bar_index * 0.08:.2f}s" '
                'repeatCount="indefinite"/></rect>'
            )
        body += renderer.text('Spotify ↗', 202, 150, 14, '#ddd', 75)
        label = f'{track["title"]} · {track["artist"]} · {track["album"]}'
        renderer.write(f'music-{index}.svg', renderer.svg(label, 293, 184, body))


def image(name: str, alt: str, width: str = '100%') -> str:
    """Retorna uma imagem local com caminho relativo e texto alternativo."""

    return f'<img src="./src/ascii/{name}.svg" width="{width}" alt="{escape(alt, quote=True)}" />'


def linked_image(url: str, name: str, alt: str, width: str) -> str:
    """Retorna um cartão clicável sem introduzir caminhos absolutos."""

    return f'<a href="{escape(url, quote=True)}">{image(name, alt, width)}</a>'


def render_header(identity: Mapping[str, Any]) -> str:
    """Monta a hero e os quatro contatos na ordem definida pelo profile.json."""

    hero = identity['hero']
    header = (
        f'<p align="center"><img src="./src/ascii/{hero["asset"]}" width="100%" '
        f'alt="{escape(hero["alt"], quote=True)}" /></p>'
        '<p align="center" style="white-space:nowrap">'
    )
    for contact in identity['contacts']:
        button = image(contact['asset'].removesuffix('.svg'), contact['alt'], '25%')
        url = contact.get('url')
        header += f'<a href="{escape(url, quote=True)}">{button}</a>' if url else button
    return header + '\n'


def render_readme(data: Profile, renderer: SvgRenderer, support_path: Path, root_dir: Path) -> None:
    """Escreve o snapshot do cabeçalho e o README com links dos dados atuais."""

    header = render_header(data['profile'])
    support_path.write_text(header, encoding='utf-8')
    parts = [image('featured', 'Featured projects')]
    for project in data['projects']:
        parts.append(
            linked_image(
                project['url'],
                f'proj-{project["slug"]}',
                f'{project["title"]} · {project["status"]}',
                '50%',
            )
        )
    parts.append(image('stack-heading', 'Technology stack'))
    for index, (label, value) in enumerate(data['stack'], 1):
        width = '100%' if index == len(data['stack']) else '50%'
        parts.append(image(f'stack-{index}', f'{label} · {value}', width))
    parts += [
        image('activity-heading', 'GitHub activity'),
        image('contributions', 'GitHub contribution calendar'),
        image('listening-heading', 'Listening'),
    ]
    for index, track in enumerate(data['tracks'], 1):
        parts.append(
            linked_image(
                track['url'], f'music-{index}', f'{track["title"]} · {track["artist"]}', '33.333%'
            )
        )
    content = header + ''.join(parts) + '</p>\n\n'
    content += (
        '<!-- Generated by .github/scripts/build_profile.py. '
        'The original hero and contact SVGs are preserved. '
        'Edit profile.json for content; see CONTRIBUTING.md. Activity updates via GitHub Actions. '
        'Geist Pixel is licensed under the SIL Open Font License; see src/ascii/OFL.txt. -->\n'
    )
    (root_dir / 'README.md').write_text(content, encoding='utf-8')


def generate_profile(
    profile_path: Path = PROFILE_PATH,
    glyph_path: Path = GLYPH_PATH,
    root_dir: Path = ROOT_DIR,
) -> None:
    """Valida dados e gera somente os ativos derivados do layout Bento."""

    data = load_profile(profile_path)
    ensure_protected_assets(root_dir)
    renderer = SvgRenderer(load_glyph_catalog(glyph_path), root_dir / 'src' / 'ascii')
    for name, label, right in (
        ('featured', '01 / Featured projects', 'Selected work'),
        ('stack-heading', '02 / Technology stack', 'Tools and methods'),
        ('activity-heading', '03 / GitHub activity', 'Contributions'),
        ('listening-heading', '04 / Listening', 'On rotation'),
    ):
        render_heading(renderer, name, label, right)
    render_projects(renderer, data['projects'])
    render_stack(renderer, data['stack'])
    render_music(renderer, data['tracks'])
    render_readme(data, renderer, profile_path.parent / 'hero-contact.html', root_dir)


def main() -> None:
    """Ponto de entrada do gerador executado pelo README e pelo workflow."""

    try:
        generate_profile()
    except ValueError as exc:
        raise SystemExit(f'Erro de configuração: {exc}') from exc


if __name__ == '__main__':
    main()
