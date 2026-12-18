"""Generate the black Bento profile from profile.json and Geist Pixel outlines.

Run from any directory with Python 3. No third-party packages are required.
"""
from pathlib import Path
from html import escape
import json, math, re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / 'src' / 'ascii'
OUT.mkdir(parents=True, exist_ok=True)
FONT = json.loads((HERE / 'geist-pixel-glyphs.json').read_text(encoding='utf-8'))
GLYPHS = FONT['glyphs']

def esc(value):
    return escape(str(value), quote=True)

def measure(text, size):
    return sum(GLYPHS.get(c, GLYPHS['?'])[0] for c in text) * size / FONT['units']

def txt(text, x, y, size=16, color='#ddd', max_width=None):
    text = str(text)
    if max_width and measure(text, size) > max_width:
        size *= max_width / measure(text, size)
    scale = size / FONT['units']
    pos, parts = 0, []
    for c in text:
        c = c if c in GLYPHS else '?'
        width, path = GLYPHS[c]
        if path:
            parts.append(f'<use href="#g{ord(c)}" transform="translate({pos} 0)"/>')
        pos += width
    return f'<g fill="{color}" transform="translate({x} {y}) scale({scale:.6f} {-scale:.6f})">{"".join(parts)}</g>'

def svg(label, width, height, body):
    # Only include glyphs used by this image. SVG images do not load web fonts.
    codes = sorted({int(n) for n in re.findall(r'href="#g(\d+)"', body)})
    defs = ''.join(f'<path id="g{n}" d="{GLYPHS[chr(n)][1]}"/>' for n in codes)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title">'
            f'<title id="title">{esc(label)}</title><defs>{defs}</defs>{body}</svg>\n')

def write(name, content):
    (OUT / name).write_text(content, encoding='utf-8')

def surface(w, h):
    # Keep the canvas transparent so the gaps between adjacent cards inherit
    # GitHub's theme; only the card itself uses the cover's black background.
    return (f'<rect x="4.5" y="4.5" width="{w-9}" height="{h-9}" rx="14" '
            'fill="#0a0a0a" stroke="#333"/>')

def wrap(text, size, width):
    lines, line = [], ''
    for word in text.split():
        trial = (line + ' ' + word).strip()
        if line and measure(trial, size) > width:
            lines.append(line)
            line = word
        else:
            line = trial
    if line:
        lines.append(line)
    return lines

def heading(name, label, right):
    # Section labels stay transparent, matching the original profile headings.
    b = txt(label, 12, 22, 16, '#bbb', 850)
    b += txt(right, 730, 22, 11, '#888', 138)
    write(name + '.svg', svg(label, 880, 30, b))

def projects(items):
    for p in items:
        b = surface(440, 164)
        b += txt('PROJECT / ' + p['index'], 16, 28, 12, '#999')
        status = p['status']
        sw = min(135, measure(status, 12) + 20)
        b += f'<rect x="{424-sw:.1f}" y="13" width="{sw:.1f}" height="23" rx="11" fill="#151515" stroke="#444"/>'
        b += txt(status, round(434-sw, 1), 29, 12, '#ddd', sw-15)
        b += '<path d="M16 42H424" stroke="#292929"/>'
        b += txt(p['title'], 16, 72, 23, '#f1f1f1', 408)
        lines = wrap(p['description'], 15, 400)
        for j, line in enumerate(lines[:2]):
            b += txt(line, 16, 97 + 19*j, 15, '#bbb', 405)
        b += '<path d="M16 128H424" stroke="#292929"/>'
        b += txt(p['stack'], 16, 151, 13, '#aaa', 325)
        b += txt('↗', 405, 152, 17, '#ddd')
        write('proj-' + p['slug'] + '.svg', svg(p['title'] + ' · ' + status + ' · ' + p['description'], 440, 164, b))

def stack(rows):
    # Six compact tiles and a full-width tile for methods.
    for i, (label, value) in enumerate(rows, 1):
        w = 880 if i == len(rows) else 440
        h = 116 if w == 880 else 126
        b = surface(w, h) + txt(label, 16, 32, 17, '#eee', w-32)
        b += '<path d="M16 46H' + str(w-16) + '" stroke="#292929"/>'
        for j, line in enumerate(wrap(value, 15, w-32)[:3]):
            b += txt(line, 16, 73+j*24, 15, '#bbb', w-32)
        write(f'stack-{i}.svg', svg(label + ' · ' + value, w, h, b))

def music(tracks):
    for i, p in enumerate(tracks, 1):
        b = surface(293, 184)
        b += f'<image x="16" y="16" width="62" height="62" href="{p["art"]}"/>'
        b += txt('TRACK / ' + f'{i:02}', 90, 29, 11, '#999', 186)
        b += txt(p['title'], 90, 51, 20, '#eee', 186)
        b += txt(p['artist'], 90, 72, 13, '#bbb', 186)
        b += txt(p['album'], 16, 100, 14, '#aaa', 261)
        b += '<path d="M16 110H277" stroke="#292929"/>'
        for j in range(14):
            x, height = 17+j*6, 5 + (j*17+i*11) % 23
            b += (f'<rect x="{x}" y="{143-height/2:.1f}" width="3" height="{height}" rx="1" fill="#aaa">'
                  f'<animate attributeName="height" values="{height};{max(3,height//3)};{height}" '
                  f'dur="{.9+j*.03:.2f}s" begin="-{j*.08:.2f}s" repeatCount="indefinite"/></rect>')
        b += txt('Spotify ↗', 202, 150, 14, '#ddd', 75)
        write(f'music-{i}.svg', svg(p['title'] + ' · ' + p['artist'] + ' · ' + p['album'], 293, 184, b))

def image(name, alt, width='100%'):
    return f'<img src="./src/ascii/{name}.svg" width="{width}" alt="{esc(alt)}" />'

def link(url, name, alt, width):
    return f'<a href="{esc(url)}">{image(name, alt, width)}</a>'

def readme(data):
    # The live hero and contact images are intentionally preserved.
    header = (HERE / 'hero-contact.html').read_text(encoding='utf-8')
    parts = [image('featured', 'Featured projects')]
    for p in data['projects']:
        parts.append(link(p['url'], 'proj-' + p['slug'], p['title'] + ' · ' + p['status'], '50%'))
    parts.append(image('stack-heading', 'Technology stack'))
    for i, (label, value) in enumerate(data['stack'], 1):
        parts.append(image(f'stack-{i}', label + ' · ' + value, '100%' if i == len(data['stack']) else '50%'))
    parts += [image('activity-heading', 'GitHub activity'), image('contributions', 'GitHub contribution calendar'),
              image('listening-heading', 'Listening')]
    for i, p in enumerate(data['tracks'], 1):
        parts.append(link(p['url'], f'music-{i}', p['title'] + ' · ' + p['artist'], '33.333%'))
    content = header + ''.join(parts) + '</p>\n\n'
    content += ('<!-- Generated by .github/scripts/build_profile.py. '
                'The original hero and contact SVGs are preserved. '
                'Edit profile.json for content. Activity updates via GitHub Actions. '
                'Geist Pixel is licensed under the SIL Open Font License; see src/ascii/OFL.txt. -->\n')
    (ROOT / 'README.md').write_text(content, encoding='utf-8')

def main():
    data = json.loads((HERE / 'profile.json').read_text(encoding='utf-8'))
    for name, label, right in [
        ('featured', '01 / Featured projects', 'Selected work'),
        ('stack-heading', '02 / Technology stack', 'Tools and methods'),
        ('activity-heading', '03 / GitHub activity', 'Contributions'),
        ('listening-heading', '04 / Listening', 'On rotation')
    ]:
        heading(name, label, right)
    projects(data['projects'])
    stack(data['stack'])
    music(data['tracks'])
    readme(data)

if __name__ == '__main__':
    main()
