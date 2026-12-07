import base64
import html
import io
import os
import re
import sys
from xml.sax.saxutils import escape

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(ROOT, 'img')
FONT = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('INTER_WOFF2', '')
FAMILY = "InterEmbed,Inter,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"

THEMES = {
    'dark': dict(bg='#0d1117', border='#30363d', text='#e6edf3', muted='#8b949e', link='#4493f8',
                 btn='#21262d', btn_border='#3d444d', green='#3fb950'),
    'light': dict(bg='#ffffff', border='#d1d9e0', text='#1f2328', muted='#59636e', link='#0969da',
                  btn='#f6f8fa', btn_border='#d1d9e0', green='#1a7f37'),
}

LANG = {'Flask': '#3572A5', 'MySQL': '#e38c00', 'Bootstrap': '#7952b3', 'Next.js': '#3178c6',
        'Prisma': '#5a67d8', 'PostgreSQL': '#336791', 'Laravel': '#f05340', 'React': '#61dafb',
        'Go': '#00ADD8', 'Livewire': '#fb70a9'}

PROJECTS = [
    dict(key='memospace', title='MemoSpace', public=True, online=True,
         site='https://memospace.mibersduoanam.my.id', repo='https://github.com/max-codevs369/MemoSpaceSystemV2',
         desc='Aplikasi catatan pribadi tanpa akun. Mendukung pencarian, filter tanggal dan jam, autosave, serta ekspor ke TXT, MD, dan PDF.',
         stack=['Flask', 'PostgreSQL', 'Bootstrap']),
    dict(key='mibers', title='Mibers Duo Anam', public=False, online=True,
         site='https://mibersduoanam.my.id', repo=None,
         desc='Website kelas untuk pengumuman, obrolan, galeri, jadwal piket, dan notifikasi push, lengkap dengan panel pengurus.',
         stack=['Next.js', 'Prisma', 'PostgreSQL']),
    dict(key='kas', title='Kas MI 1B', public=False, online=True,
         site='https://finance.mibersduoanam.my.id', repo=None,
         desc='Pencatatan kas kelas: tagihan berkala, pembayaran QRIS dan tunai, verifikasi bendahara, pengingat WhatsApp, dan laporan.',
         stack=['Laravel', 'React', 'PostgreSQL']),
    dict(key='resumate', title='ResuMate', public=True, online=True,
         site='https://resumate.alwaysdata.net', repo='https://github.com/max-codevs369/resumate',
         desc='Pembuat CV ramah ATS: 10 template per profesi, editor dengan pratinjau langsung, PDF teks asli, dan cek peluang lolos dengan AI.',
         stack=['Laravel', 'React', 'MySQL']),
    dict(key='fintrack', title='FinTrack', public=True, online=True,
         site='https://fintrack-money.netlify.app', repo='https://github.com/max-codevs369/Fintrack',
         desc='Pengelola keuangan pribadi: banyak dompet, anggaran, tagihan rutin, target tabungan, grafik, dan notifikasi push di HP.',
         stack=['Go', 'React', 'PostgreSQL']),
    dict(key='genzchat', title='GenZ Chat', public=True, online=True,
         site='https://chat.mibersduoanam.my.id', repo='https://github.com/max-codevs369/genzchat',
         desc='Aplikasi chat ala WhatsApp: pesan realtime, foto, pesan suara, status 24 jam, serta telepon video dan telepon grup.',
         stack=['Laravel', 'Livewire', 'PostgreSQL']),
]


def access(pr):
    links = []
    if pr['online'] and pr['site']:
        links.append(('website', pr['site']))
    if pr['public'] and pr['repo']:
        links.append(('repo', pr['repo']))
    return links


def measure(text, size, bold=1.0):
    if not FONT:
        return len(text) * size * 0.58
    f = TTFont(FONT)
    cmap, hmtx, upm = f.getBestCmap(), f['hmtx'], f['head'].unitsPerEm
    return sum(hmtx[cmap[ord(c)]][0] for c in text if ord(c) in cmap) * size / upm * bold


def wrap(text, limit):
    lines, cur = [], ''
    for w in text.split():
        if cur and len(cur) + len(w) + 1 > limit:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + ' ' + w).strip()
    return lines + [cur]


def save(name, svg):
    open(os.path.join(IMG, name), 'w', encoding='utf-8', newline='\n').write(svg)


def card(t, pr):
    W, H = 440, 176
    title_w = measure(pr['title'], 16, 1.04)
    vis = 'Publik' if pr['public'] else 'Privat'
    pill_x = 24 + title_w + 10
    pill_w = measure(vis, 11) + 18
    desc = ''.join(f'<text x="24" y="{78 + i * 19}" font-size="13" fill="{t["muted"]}">{escape(l)}</text>'
                   for i, l in enumerate(wrap(pr['desc'], 58)[:3]))
    x, stack = 24, []
    for name in pr['stack']:
        stack.append(f'<circle cx="{x + 5}" cy="{150}" r="5" fill="{LANG.get(name, t["muted"])}"/>'
                     f'<text x="{x + 15}" y="{154}" font-size="12" fill="{t["muted"]}">{escape(name)}</text>')
        x += 15 + measure(name, 12) + 18
    status_color = t['green'] if pr['online'] else t['muted']
    status = 'Online' if pr['online'] else 'Offline'
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FAMILY}" role="img" aria-label="{escape(pr['title'])}">
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="6" fill="{t["bg"]}" stroke="{t["border"]}"/>
<text x="24" y="42" font-size="16" font-weight="600" fill="{t["link"]}">{escape(pr['title'])}</text>
<rect x="{pill_x:.0f}" y="28" width="{pill_w:.0f}" height="20" rx="10" fill="none" stroke="{t["border"]}"/>
<text x="{pill_x + pill_w / 2:.0f}" y="42" text-anchor="middle" font-size="11" font-weight="500" fill="{t["muted"]}">{vis}</text>
<circle cx="{W - 70}" cy="38" r="4" fill="{status_color}"/>
<text x="{W - 60}" y="42" font-size="12" fill="{t["muted"]}">{status}</text>
{desc}
{''.join(stack)}
</svg>'''
    return svg


def button(t, kind):
    W, H = 212, 36
    label = 'Website' if kind == 'website' else 'Repository'
    arrow = f'<path d="M{W / 2 - 6 + measure(label, 13, 1.03) / 2 + 8:.1f} 22 l6 -6 m-4.5 0 h4.5 v4.5" fill="none" stroke="{t["muted"]}" stroke-width="1.3" stroke-linecap="round"/>'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FAMILY}" role="img" aria-label="{label}">
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="6" fill="{t["btn"]}" stroke="{t["btn_border"]}"/>
<text x="{W / 2 - 6}" y="23" text-anchor="middle" font-size="13" font-weight="500" fill="{t["text"]}">{label}</text>
{arrow}
</svg>'''


def embed(svg):
    if not FONT:
        return svg
    chars = ''.join(sorted(set(html.unescape(''.join(re.findall(r'>([^<>]+)<', svg)))) | set(' ')))
    font = TTFont(FONT)
    opts = subset.Options()
    opts.flavor = 'woff2'
    opts.layout_features = ['kern', 'liga', 'calt']
    sub = subset.Subsetter(opts)
    sub.populate(text=chars)
    sub.subset(font)
    buf = io.BytesIO()
    font.flavor = 'woff2'
    font.save(buf)
    data = base64.b64encode(buf.getvalue()).decode()
    style = f'<style>@font-face{{font-family:InterEmbed;src:url(data:font/woff2;base64,{data}) format("woff2");font-weight:100 900}}</style>'
    return re.sub(r'(<svg\b[^>]*>)', lambda m: m.group(1) + style, svg, count=1)


def picture(base, alt, width):
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="img/{base}.svg" />'
            f'<source media="(prefers-color-scheme: light)" srcset="img/{base}-light.svg" />'
            f'<img src="img/{base}.svg" width="{width}" alt="{alt}" /></picture>')


def table():
    cells = []
    for pr in PROJECTS:
        buttons = ' '.join(f'<a href="{url}">{picture("btn-" + kind, "Website" if kind == "website" else "Repository", "48%")}</a>'
                           for kind, url in access(pr))
        cells.append(f'<td width="50%" valign="top">\n{picture("card-" + pr["key"], pr["title"], "100%")}\n<br />\n{buttons}\n</td>')
    if len(cells) % 2:
        cells[-1] = (cells[-1].replace('<td width="50%" valign="top">', '<td colspan="2" align="center" valign="top">', 1)
                     .replace('width="100%"', 'width="50%"', 1).replace('width="48%"', 'width="24%"'))
    rows = ['<tr>\n' + '\n'.join(cells[i:i + 2]) + '\n</tr>' for i in range(0, len(cells), 2)]
    return '<table>\n' + '\n'.join(rows) + '\n</table>'


for mode, t in THEMES.items():
    sfx = '' if mode == 'dark' else '-light'
    for pr in PROJECTS:
        save(f'card-{pr["key"]}{sfx}.svg', embed(card(t, pr)))
    for kind in ('website', 'repo'):
        save(f'btn-{kind}{sfx}.svg', embed(button(t, kind)))

readme = os.path.join(ROOT, 'README.md')
text = open(readme, encoding='utf-8').read()
start = text.index('<table>', text.index('## Project'))
end = text.index('</table>', start) + len('</table>')
open(readme, 'w', encoding='utf-8', newline='\n').write(text[:start] + table() + text[end:])
print('ok')
