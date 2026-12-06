import json
import os
import sys
import urllib.request
from xml.sax.saxutils import escape

USER = os.environ.get('GH_USER', 'max-codevs369')
OUT = sys.argv[1] if len(sys.argv) > 1 else 'dist'
FAMILY = "'Segoe UI',-apple-system,BlinkMacSystemFont,Inter,Roboto,Helvetica,Arial,sans-serif"
SKIP_LANGS = {'Jupyter Notebook', 'CSS', 'SCSS', 'HTML'}

THEMES = {
    '': dict(bg='#0d1117', border='#30363d', text='#e6edf3', muted='#8b949e', accent='#38bdf8', track='#21262d'),
    '-light': dict(bg='#ffffff', border='#d1d9e0', text='#1f2328', muted='#59636e', accent='#7c3aed', track='#eff2f5'),
}

QUERY = '''
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    publicRepos: repositories(privacy: PUBLIC, ownerAffiliations: OWNER) { totalCount }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
      totalPullRequestContributions
      totalIssueContributions
      contributionCalendar { totalContributions weeks { contributionDays { contributionCount } } }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
      nodes {
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}
'''


def fetch():
    token = os.environ['GITHUB_TOKEN']
    req = urllib.request.Request(
        'https://api.github.com/graphql',
        data=json.dumps({'query': QUERY, 'variables': {'login': USER}}).encode(),
        headers={'Authorization': f'bearer {token}', 'Content-Type': 'application/json', 'User-Agent': 'profile-stats'},
    )
    body = json.load(urllib.request.urlopen(req, timeout=30))
    if body.get('errors'):
        raise SystemExit(body['errors'])
    u = body['data']['user']
    c = u['contributionsCollection']
    langs = {}
    for repo in u['repositories']['nodes']:
        for e in repo['languages']['edges']:
            name = e['node']['name']
            if name in SKIP_LANGS:
                continue
            size, count, color = langs.get(name, (0, 0, e['node']['color']))
            langs[name] = (size + e['size'], count + 1, e['node']['color'] or color)
    return dict(
        contributions=c['contributionCalendar']['totalContributions'],
        commits=c['totalCommitContributions'] + c['restrictedContributionsCount'],
        active=sum(1 for w in c['contributionCalendar']['weeks'] for day in w['contributionDays'] if day['contributionCount']),
        repos=u['publicRepos']['totalCount'],
        langs=langs,
    )


def num(n):
    return f'{n:,}'.replace(',', '.')


def frame(t, label, body, h=180):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="440" height="{h}" viewBox="0 0 440 {h}" font-family="{FAMILY}" role="img" aria-label="{escape(label)}">
<rect x=".5" y=".5" width="439" height="{h - 1}" rx="6" fill="{t["bg"]}" stroke="{t["border"]}"/>
<text x="24" y="36" font-size="14" font-weight="600" fill="{t["text"]}">{escape(label)}</text>
{body}
</svg>
'''


def stats_svg(t, d):
    tiles = [
        ('Kontribusi setahun', d['contributions']),
        ('Commit setahun', d['commits']),
        ('Hari aktif setahun', d['active']),
        ('Repositori publik', d['repos']),
    ]
    out = []
    for i, (label, value) in enumerate(tiles):
        x = 24 + (i % 2) * 204
        y = 56 + (i // 2) * 56
        out.append(f'<text x="{x}" y="{y + 26}" font-size="24" font-weight="700" fill="{t["text"]}">{num(value)}</text>'
                   f'<text x="{x}" y="{y + 44}" font-size="12" fill="{t["muted"]}">{escape(label)}</text>')
    return frame(t, 'Aktivitas GitHub', ''.join(out))


def langs_svg(t, d):
    scored = {name: ((size ** 0.5) * (count ** 0.5), color) for name, (size, count, color) in d['langs'].items() if name not in SKIP_LANGS}
    items = sorted(scored.items(), key=lambda kv: -kv[1][0])
    total = sum(v[0] for _, v in items) or 1
    top = items[:6]
    rest = sum(v[0] for _, v in items[6:])
    if rest:
        top.append(('Lainnya', (rest, t['muted'])))
    bar, x, width = [], 24.0, 392.0
    for name, (size, color) in top:
        w = width * size / total
        bar.append(f'<rect x="{x:.2f}" y="52" width="{max(w, 0):.2f}" height="10" fill="{color or t["muted"]}"/>')
        x += w
    clip = '<clipPath id="bar"><rect x="24" y="52" width="392" height="10" rx="5"/></clipPath>'
    legend = []
    for i, (name, (size, color)) in enumerate(top[:8]):
        lx = 24 + (i % 2) * 204
        ly = 94 + (i // 2) * 21
        pct = size * 100 / total
        legend.append(f'<circle cx="{lx + 5}" cy="{ly - 4}" r="5" fill="{color or t["muted"]}"/>'
                      f'<text x="{lx + 16}" y="{ly}" font-size="12" fill="{t["text"]}">{escape(name)}</text>'
                      f'<text x="{lx + 180}" y="{ly}" text-anchor="end" font-size="12" fill="{t["muted"]}">{pct:.1f}%</text>')
    body = f'<defs>{clip}</defs><rect x="24" y="52" width="392" height="10" rx="5" fill="{t["track"]}"/><g clip-path="url(#bar)">{"".join(bar)}</g>{"".join(legend)}'
    return frame(t, 'Bahasa yang sering dipakai', body)


def main():
    data = fetch() if os.environ.get('GITHUB_TOKEN') else json.load(open(os.environ['STATS_FIXTURE'], encoding='utf-8'))
    os.makedirs(OUT, exist_ok=True)
    for sfx, t in THEMES.items():
        open(os.path.join(OUT, f'stats{sfx}.svg'), 'w', encoding='utf-8', newline='\n').write(stats_svg(t, data))
        open(os.path.join(OUT, f'langs{sfx}.svg'), 'w', encoding='utf-8', newline='\n').write(langs_svg(t, data))
    print(json.dumps({k: v for k, v in data.items() if k != 'langs'}), len(data['langs']), 'languages')


main()
