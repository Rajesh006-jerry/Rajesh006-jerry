#!/usr/bin/env python3
"""Generates every animated SVG card for the GitHub profile README.
Usage:  GITHUB_TOKEN=... python profile/render.py      (STATIC=1 -> final frame, no animation)
Cards are written to profile/cards/. No JavaScript: CSS keyframes + SMIL only, fonts subset & embedded."""
import os, io, re, json, math, base64, random, subprocess, urllib.request, urllib.error, datetime as dt
from html import escape as _esc
from pathlib import Path

HERE = Path(__file__).parent
OUT, CACHE = HERE / 'cards', HERE / '.cache'
STATIC = os.environ.get('STATIC') == '1'
TOKEN = os.environ.get('GITHUB_TOKEN', '')

# ───────────────────────── your details (edit here) ─────────────────────────
P = dict(
    login='Rajesh006-jerry', name='Rajesh S',
    roles=['MERN Stack Developer', 'Full-Stack Web Engineer', 'React & Node.js Builder', 'REST API Architect'],
    location='Chennai, Tamil Nadu, India',
    college='BCA · University of Madras · 2022–2025',
    learning='TypeScript · Redis · Microservices · CI/CD',
    status='MERN intern @ Bigziel',
    portfolio='https://rajesh006-jerry.github.io/PORTFOLIO',
    links=dict(
        portfolio=('Portfolio', 'googlechrome', 'https://rajesh006-jerry.github.io/PORTFOLIO'),
        linkedin=('LinkedIn', 'linkedin', 'https://linkedin.com/in/rajesh-s-a58a342a8'),
        email=('Email', 'gmail', 'mailto:rajeshs18022006@gmail.com'),
        leetcode=('LeetCode', 'leetcode', 'https://leetcode.com/u/Rajesh006-jerry/'),
        codechef=('CodeChef', 'codechef', 'https://www.codechef.com/users/rajesh006_jerry'),
        gfg=('GeeksforGeeks', 'geeksforgeeks', 'https://www.geeksforgeeks.org/user/rajesh006_jerry/'),
        hackerrank=('HackerRank', 'hackerrank', 'https://www.hackerrank.com/rajesh006_jerry')),
    # name, slug, headline, sub, progress 0-1 (edit with your real numbers)
    platforms=[('LeetCode', 'leetcode', 'Problem Solver', 'Consistent practice', .55),
               ('CodeChef', 'codechef', '2-star Rated', 'Contest participant', 2 / 7),
               ('GeeksforGeeks', 'geeksforgeeks', 'Problem Solver', 'DSA practice', .5),
               ('HackerRank', 'hackerrank', '5-star', 'JavaScript & SQL', 1.0)],
    projects=[('CRM & Smart Quotation System', 'crm-smart-quotation',
               'Client-side CRM for customers, products and pricing rules with automatic quotation generation and PDF export.',
               'JavaScript', ['html5', 'css3', 'javascript']),
              ('Employee Management System', 'hrms-employee-management',
               'Role-based HRMS with webcam attendance, leave, payroll, PDF payslips, analytics and department ticketing.',
               'JavaScript', ['html5', 'css3', 'javascript']),
              ('SoftMeet Booking Hub', 'softmeet-booking-hub',
               'Appointment platform with live calendar, slot validation, chatbot assistant and CRM lead conversion.',
               'JavaScript', ['html5', 'css3', 'javascript']),
              ('Emergency Medical Store', 'emergency-medical-store',
               'Mobile-first pharmacy app with cart, COD/UPI checkout, doctor booking and GPS-based SOS alerts.',
               'JavaScript', ['html5', 'css3', 'javascript'])],
    chat=[('who are you?', 'Rajesh S, a MERN stack developer from Chennai.'),
          ('what do you do at work?', 'Intern at Bigziel: React, Node, Express and MongoDB features.'),
          ('what have you built?', 'A CRM, an HRMS, a booking hub and an emergency medical store.'),
          ('any leadership?', 'Led a team of 4. President of my college students\u2019 union.')],
)
TOOLS = {  # slug: (label, brand hex)
    'react': ('React', '61DAFB'), 'javascript': ('JavaScript', 'F7DF1E'), 'typescript': ('TypeScript', '3178C6'),
    'html5': ('HTML5', 'E34F26'), 'css3': ('CSS3', '1572B6'), 'redux': ('Redux', '764ABC'),
    'tailwindcss': ('Tailwind', '06B6D4'), 'bootstrap': ('Bootstrap', '7952B3'), 'axios': ('Axios', '5A29E4'),
    'nodedotjs': ('Node.js', '5FA04E'), 'express': ('Express', '000000'), 'jsonwebtokens': ('JWT', '000000'),
    'postman': ('Postman', 'FF6C37'), 'mongodb': ('MongoDB', '47A248'), 'mysql': ('MySQL', '4479A1'),
    'redis': ('Redis', 'DC382D'), 'git': ('Git', 'F05032'), 'github': ('GitHub', '181717'),
    'vercel': ('Vercel', '000000'), 'visualstudiocode': ('VS Code', '007ACC'), 'githubactions': ('Actions', '2088FF'),
    'cursor': ('Cursor', '000000'), 'githubcopilot': ('Copilot', '000000'), 'claude': ('Claude', 'D97757'),
    'googlegemini': ('Gemini', '8E75B2'), 'googlechrome': ('Chrome', '4285F4'), 'gmail': ('Gmail', 'EA4335'),
    'linkedin': ('LinkedIn', '0A66C2'), 'leetcode': ('LeetCode', 'FFA116'), 'codechef': ('CodeChef', '5B4638'),
    'geeksforgeeks': ('GfG', '2F8D46'), 'hackerrank': ('HackerRank', '2EC866')}
RINGS = [('FRONTEND', 'tangerine', ['react', 'javascript', 'typescript', 'html5', 'css3', 'redux', 'tailwindcss', 'bootstrap', 'axios']),
         ('BACKEND & DATABASE', 'sage', ['nodedotjs', 'express', 'jsonwebtokens', 'postman', 'mongodb', 'mysql', 'redis']),
         ('TOOLS & AI', 'butter', ['git', 'github', 'postman', 'vercel', 'visualstudiocode', 'githubactions', 'cursor', 'githubcopilot', 'claude', 'googlegemini'])]
ORBIT = ['react', 'nodedotjs', 'mongodb', 'express', 'javascript', 'typescript', 'redis', 'git']

# ───────────────────────── palette / helpers ─────────────────────────
BG, BORDER, TEXT, MUTED = '#0F1012', '#26292E', '#F3EEE6', '#A29C94'
TANG, BUTTER, SAGE, BLUSH = '#FF8A3D', '#FFD45C', '#8FD694', '#FF9EB1'
ACC = dict(tangerine=TANG, butter=BUTTER, sage=SAGE, blush=BLUSH)
HEAT = ['#1C1E22', '#2E4429', '#4C7A38', '#8FD694', '#FFD45C', '#FF8A3D']
esc = lambda s: _esc(str(s), quote=True)
sm = lambda s: '' if STATIC else s          # SMIL only when animating


def rgb(h):
    h = h.lstrip('#'); h = ''.join(ch * 2 for ch in h) if len(h) == 3 else h
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]
def hx(c): return '#%02X%02X%02X' % tuple(max(0, min(255, round(v))) for v in c)
def mix(a, b, t): A, B = rgb(a), rgb(b); return hx([A[i] + (B[i] - A[i]) * t for i in range(3)])
def lum(h): r, g, b = rgb(h); return (0.299 * r + 0.587 * g + 0.114 * b) / 255
def fmt(n): return f'{n / 1000:.1f}k'.replace('.0k', 'k') if n >= 1000 else str(n)
def fdate(d): return f'{d:%b} {d.day}, {d.year}'
def kf(name, frames):
    d = {}
    for p, s in frames: d[p] = s
    return '@keyframes ' + name + '{' + ''.join(f'{p}{{{s}}}' for p, s in d.items()) + '}'
def pct(x): return f'{x:.2f}%'.rstrip('0').rstrip('.') if '.' in f'{x:.2f}' else f'{x}%'


# ───────────────────────── assets: fonts + icons ─────────────────────────
FONTS = {'b5': ('Bricolage Grotesque', 500, 'bricolage-grotesque-latin-500-normal.woff', 'bricolage-grotesque'),
         'b7': ('Bricolage Grotesque', 700, 'bricolage-grotesque-latin-700-normal.woff', 'bricolage-grotesque'),
         'b8': ('Bricolage Grotesque', 800, 'bricolage-grotesque-latin-800-normal.woff', 'bricolage-grotesque'),
         'm': ('Fragment Mono', 400, 'fragment-mono-latin-400-normal.woff', 'fragment-mono')}


def ensure_assets():
    """Installs @fontsource fonts + simple-icons via npm and writes profile/icons.json (only what is missing)."""
    if os.environ.get('SKIP_ASSETS') or ((CACHE / 'node_modules' / '@fontsource').exists() and (HERE / 'icons.json').exists()): return
    try:
        subprocess.run(['npm', 'install', '--prefix', str(CACHE), '@fontsource/bricolage-grotesque@5', '@fontsource/fragment-mono@5',
                        'simple-icons@11', '--no-audit', '--no-fund', '--silent'], check=True, timeout=240)
        js = ("const si=require('simple-icons'),want=new Set(process.argv[2].split(',')),o={};"
              "for(const v of Object.values(si)) if(v&&v.slug&&want.has(v.slug)) o[v.slug]={path:v.path,hex:v.hex};"
              "require('fs').writeFileSync(process.argv[1],JSON.stringify(o))")
        subprocess.run(['node', '-e', js, str(HERE / 'icons.json'), ','.join(TOOLS)], check=True, cwd=CACHE, timeout=120)
    except Exception as e:
        print('! could not fetch fonts/icons (using fallbacks):', e)


class Fonts:
    def __init__(s): s.c = {}
    def path(s, k):
        p = CACHE / 'node_modules' / '@fontsource' / FONTS[k][3] / 'files' / FONTS[k][2]
        return p if p.exists() else None
    def tt(s, k):
        if k not in s.c:
            p = s.path(k)
            if p:
                from fontTools.ttLib import TTFont
                f = TTFont(str(p)); s.c[k] = (f.getBestCmap(), f['hmtx'], f['head'].unitsPerEm)
            else: s.c[k] = None
        return s.c[k]
    def width(s, k, t, size):
        m = s.tt(k)
        if not m: return len(t) * size * (0.6 if k == 'm' else 0.54)
        cm, hm, u = m
        return sum(hm[cm[ord(ch)]][0] if ord(ch) in cm else u * .5 for ch in t) / u * size
    def b64(s, k, chars):
        p = s.path(k)
        if not p: return None
        from fontTools import subset
        o = subset.Options(); o.layout_features = ['kern']; o.notdef_outline = False; o.name_IDs = [1, 2]; o.hinting = False
        f = subset.load_font(str(p), o); sb = subset.Subsetter(o)
        sb.populate(text=''.join(sorted(chars))); sb.subset(f)
        f.flavor = 'woff'; buf = io.BytesIO(); f.save(buf)
        return base64.b64encode(buf.getvalue()).decode()


ensure_assets()
FNT = Fonts()
ICONS = json.load(open(HERE / 'icons.json')) if (HERE / 'icons.json').exists() else {}
OICONS = json.load(open(HERE / 'orbit_icons.json'))      # committed logo paths, so the orbit never falls back to letters
for _a, _b in (('css3', 'css'),):
    if _a not in ICONS and _b in OICONS: ICONS[_a] = dict(path=OICONS[_b]['path'], hex=OICONS[_b]['hex'])
for _k, _v in OICONS.items(): ICONS.setdefault(_k, dict(path=_v['path'], hex=_v['hex']))


def tool_color(slug):
    h = ('#' + ICONS[slug]['hex']) if slug in ICONS else '#' + TOOLS.get(slug, ('', '888888'))[1]
    return mix(h, '#000000', .45) if lum(h) > .72 else h


# ───────────────────────── Card base ─────────────────────────
class Card:
    def __init__(s, name, w, h, frame=True, data=False, label=''):
        s.name, s.w, s.h, s.frame, s.data, s.label = name, w, h, frame, data, label or name
        s.used, s.css, s.defs, s.out = {}, [], [], []
        s.sample = False
    def add(s, *x): s.out.extend(x)
    def tw(s, t, f, size): return FNT.width(f, t, size)
    def T(s, x, y, t, f='b8', size=16, fill=TEXT, anchor='start', extra=''):
        s.used.setdefault(f, set()).update(t)
        w = s.tw(t, f, size)
        x = x - w / 2 if anchor == 'middle' else x - w if anchor == 'end' else x
        fam, wt = FONTS[f][0], FONTS[f][1]
        stack = "'Fragment Mono',ui-monospace,monospace" if f == 'm' else "'Bricolage Grotesque',system-ui,sans-serif"
        return f'<text x="{x:.1f}" y="{y:.1f}" font-family="{stack}" font-weight="{wt}" font-size="{size}" fill="{fill}" {extra}>{esc(t)}</text>'
    def logo(s, slug, x, y, size, color=None):
        ic = ICONS.get(slug)
        col = color or tool_color(slug)
        if ic:
            return f'<path transform="translate({x - size / 2:.2f} {y - size / 2:.2f}) scale({size / 24:.4f})" d="{ic["path"]}" fill="{col}"/>'
        ch = TOOLS.get(slug, (slug,))[0][0].upper()       # fallback monogram when icons.json is missing
        return s.T(x, y + size * .33, ch, 'b8', size * .95, col, 'middle')
    def wrap(s, t, f, size, maxw, lines=2):
        out, cur = [], ''
        for wd in t.split():
            if s.tw((cur + ' ' + wd).strip(), f, size) <= maxw: cur = (cur + ' ' + wd).strip()
            else: out.append(cur); cur = wd
        out.append(cur)
        if len(out) > lines: out = out[:lines]; out[-1] = out[-1].rstrip('.,') + '…'
        return out
    def svg(s):
        css = ''
        for k, chars in s.used.items():
            b = FNT.b64(k, chars | {' '})
            if b: css += (f"@font-face{{font-family:'{FONTS[k][0]}';font-weight:{FONTS[k][1]};"
                          f"src:url(data:font/woff;base64,{b}) format('woff')}}")
        css += ''.join(s.css)
        css += '@media (prefers-reduced-motion:reduce){*{animation:none!important}.smil{display:none}}'
        if STATIC: css += '*{animation:none!important}'
        body = ''.join(s.out)
        if s.frame: body = f'<rect x=".5" y=".5" width="{s.w - 1}" height="{s.h - 1}" rx="18" fill="{BG}" stroke="{BORDER}"/>' + body
        if s.sample and s.data: body += s.T(s.w - 22, 18, "SAMPLE DATA", 'm', 11, BLUSH, 'end')
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{s.w}" height="{s.h}" viewBox="0 0 {s.w} {s.h}" role="img" aria-label="{esc(s.label)}">'
                f'<title>{esc(s.label)}</title><defs><style>{css}</style>{"".join(s.defs)}</defs>{body}</svg>')


# ───────────────────────── data ─────────────────────────
def http(url, data=None, headers=None, timeout=25):
    h = {'User-Agent': 'profile-cards'}; h.update(headers or {})
    return urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h), timeout=timeout).read()


def fetch_github(login):
    if not TOKEN: raise RuntimeError('no GITHUB_TOKEN')
    now = dt.datetime.utcnow()
    def q(query, **v):
        body = json.dumps({'query': query, 'variables': v}).encode()
        r = json.loads(http('https://api.github.com/graphql', body, {'Authorization': f'bearer {TOKEN}', 'Content-Type': 'application/json'}))
        if 'errors' in r and not r.get('data'): raise RuntimeError(r['errors'])
        return r['data']
    d0 = q('query($l:String!){user(login:$l){createdAt}}', l=login)['user']['createdAt'][:4]
    yrs = range(int(d0), now.year + 1)
    al = ''.join(f'y{y}:contributionsCollection(from:"{y}-01-01T00:00:00Z",to:"{min(dt.datetime(y, 12, 31, 23, 59, 59), now):%Y-%m-%dT%H:%M:%SZ}")'
                 '{totalCommitContributions contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}' for y in yrs)
    u = q('query($l:String!){user(login:$l){name avatarUrl createdAt followers{totalCount} '
          'repositories(ownerAffiliations:OWNER,isFork:false,first:100){totalCount nodes{stargazerCount languages(first:8,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}} '
          'pullRequests{totalCount} issues{totalCount} repositoriesContributedTo(first:1,contributionTypes:[COMMIT,PULL_REQUEST,ISSUE,REPOSITORY]){totalCount} ' + al + '}}', l=login)['user']
    days, commits = {}, 0
    for y in yrs:
        cc = u[f'y{y}']; commits += cc['totalCommitContributions']
        for w in cc['contributionCalendar']['weeks']:
            for d in w['contributionDays']: days[dt.date.fromisoformat(d['date'])] = d['contributionCount']
    langs = {}
    for r in u['repositories']['nodes']:
        for e in r['languages']['edges']:
            n = e['node']['name']; langs[n] = langs.get(n, 0) + e['size']
    created = dt.datetime.fromisoformat(u['createdAt'].rstrip('Z'))
    return dict(sample=False, name=u['name'] or P['name'], avatar=u['avatarUrl'], followers=u['followers']['totalCount'],
                stars=sum(r['stargazerCount'] for r in u['repositories']['nodes']), repos=u['repositories']['totalCount'],
                prs=u['pullRequests']['totalCount'], issues=u['issues']['totalCount'], contributed=u['repositoriesContributedTo']['totalCount'],
                commits=commits, years=max(1, round((now - created).days / 365.25)), days=days, langs=sorted(langs.items(), key=lambda x: -x[1]))


def sample_data():
    rnd = random.Random(7); today = dt.date.today(); days = {}
    for i in range(3 * 365):
        d = today - dt.timedelta(i)
        days[d] = 0 if rnd.random() < (.5 if d.weekday() >= 5 else .28) else int(rnd.expovariate(1 / 4.5)) + 1
    return dict(sample=True, name=P['name'], avatar=None, followers=24, stars=12, repos=22, prs=38, issues=17, contributed=9, commits=640,
                years=3, days=days, langs=[('JavaScript', 480), ('HTML', 220), ('CSS', 140), ('TypeScript', 90), ('Python', 40), ('Shell', 20)])


def fetch_achievements(login):
    html = http(f'https://github.com/{login}?tab=achievements').decode('utf8', 'ignore')
    ms = list(re.finditer(r'alt="Achievement: ([^"]+)"', html)); out = []
    for i, m in enumerate(ms):
        seg = html[m.end(): ms[i + 1].start() if i + 1 < len(ms) else m.end() + 900]
        t = re.search(r'>\s*x(\d+)\s*<', seg[:900])
        if m.group(1) not in [o[0] for o in out]: out.append((m.group(1), int(t.group(1)) if t else 1))
    if not out: raise RuntimeError('no achievements parsed')
    return out


NT = 12                                                   # avatar mosaic is NT x NT tiles (each tile = 1 CSS animation)
HERO = HERE / 'assets' / 'hero.webp'


def load_avatar(D):
    from PIL import Image
    def jpg(im, n):
        b = io.BytesIO(); im.resize((n, n), Image.LANCZOS).save(b, 'JPEG', quality=84); return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()
    if HERO.exists():                                   # cut-out hero photo on a warm gradient backdrop
        src = Image.open(HERO).convert('RGBA')
        def comp(box):
            im = src.crop(box); g = Image.new('RGB', (2, 2))
            for xy, col in {(0, 0): '#E9742B', (1, 0): '#F5A236', (0, 1): '#F29A32', (1, 1): '#FFD45C'}.items(): g.putpixel(xy, tuple(rgb(col)))
            bg = g.resize(im.size, Image.BILINEAR).convert('RGBA'); bg.alpha_composite(im); return bg.convert('RGB')
        head, face = comp((40, 0, 600, 560)), comp((110, 0, 420, 310))
        t = head.resize((NT, NT), Image.LANCZOS)
        D['av'] = dict(photo=jpg(head, 300), mini=jpg(face, 120), tiles=[hx(t.getpixel((i, j))) for j in range(NT) for i in range(NT)], real=True)
        return
    raw = None
    for url in filter(None, [D.get('avatar'), f'https://avatars.githubusercontent.com/{P["login"]}?s=300']):
        try: raw = http(url); break
        except Exception: pass
    im = Image.open(io.BytesIO(raw)).convert('RGB') if raw else Image.new('RGB', (300, 300), tuple(rgb(TANG)))
    w, h = im.size; s_ = min(w, h); im = im.crop(((w - s_) // 2, (h - s_) // 2, (w - s_) // 2 + s_, (h - s_) // 2 + s_))
    t = im.resize((NT, NT), Image.LANCZOS)
    D['av'] = dict(photo=jpg(im, 300), mini=jpg(im, 120), tiles=[hx(t.getpixel((i, j))) for j in range(NT) for i in range(NT)], real=bool(raw))


def derive(D):
    today = max(d for d in D['days'] if d <= dt.date.today())
    D['today'] = today
    start = today - dt.timedelta(days=(today.weekday() + 1) % 7) - dt.timedelta(weeks=52)
    D['grid'] = [[(start + dt.timedelta(days=c * 7 + r)) for r in range(7)] for c in range(53)]
    cnt = lambda d: D['days'].get(d) if d <= today else None
    D['cnt'] = cnt
    nz = sorted(v for v in D['days'].values() if v > 0)
    D['q'] = [nz[int(len(nz) * f)] for f in (.2, .4, .6, .8)] if nz else [1, 2, 3, 4]
    D['lvl'] = lambda n: 0 if not n else 1 + sum(n > t for t in D['q'])
    last = [D['days'].get(today - dt.timedelta(i), 0) for i in range(365)]
    D['year_total'] = sum(last)
    ds = sorted(D['days']); D['total'] = sum(D['days'].values())
    best = (0, None, None); run = 0; st = None; prev = None
    for d in ds:
        if D['days'][d] > 0:
            if prev is not None and (d - prev).days == 1 and run: run += 1
            else: run, st = 1, d
            if run > best[0]: best = (run, st, d)
        else: run = 0
        prev = d
    D['longest'] = best
    cur, d = 0, today
    if D['days'].get(d, 0) == 0: d -= dt.timedelta(1)
    end = d
    while D['days'].get(d, 0) > 0: cur += 1; d -= dt.timedelta(1)
    D['current'] = (cur, d + dt.timedelta(1) if cur else None, end if cur else None)
    D['first'] = next((d for d in ds if D['days'][d] > 0), ds[0])
    pts = D['commits'] + D['prs'] * 6 + D['issues'] * 3 + D['stars'] * 8 + D['followers'] * 4 + D['repos']
    D['points'] = pts
    D['rank'] = next(r for r, t in [('S', 3000), ('A+', 1500), ('A', 700), ('A-', 350), ('B+', 150), ('B', 0)] if pts >= t)



# ───────────────────────── header walker: Bakugo walks TOWARDS you (3 raster parts + fire, plain CSS) ─────────────────────────
WALK_X, WALK_GROUND, WALK_S, WALK_T = 1182, 338, .64, .96      # centre x, ground y, display scale, seconds per leg cycle (.96 s = the Naruto walk gif: two steps per loop)


def walker(c):
    mp = HERE / 'assets' / 'walker.json'
    if not mp.exists(): return
    M = json.load(open(mp)); S = WALK_S; T = WALK_T; k = 1 / S                       # k: display px -> sprite px (the group is scaled by S)
    uri = lambda n: 'data:image/webp;base64,' + base64.b64encode((HERE / 'assets' / f'walker_{n}.webp').read_bytes()).decode()
    img = lambda n: f'<image href="{uri(n)}" x="{M["parts"][n]["x"]}" y="{M["parts"][n]["y"]}" width="{M["parts"][n]["w"]}" height="{M["parts"][n]["h"]}"/>'
    tx, ty = WALK_X - M['cx'] * S, WALK_GROUND - M['ground'] * S; hl, hr = M['hipL'], M['hipR']
    p = lambda v: f'{v * k:.0f}px'
    # front-on walk: a leg lifts off the floor (rises + foreshortens), swings TOWARDS the camera (bigger + lower), plants, then slides back
    # Same rhythm as the chibi Naruto walk gif (0.96 s, two steps): body snaps DOWN on every footfall, rises to its peak before the next one,
    # while the legs swap: lift + foreshorten, swing TOWARDS the camera (bigger + lower), plant, slide back.
    c.css += [kf('wkstep', [('0%', 'transform:translateY(0) scale(1,1)'), ('24%', f'transform:translateY(-{p(7)}) scale(.94,.84)'),
                            ('50%', f'transform:translateY({p(2.5)}) scale(1.08,1.12)'), ('74%', f'transform:translateY({p(.5)}) scale(1.02,1.02)'), ('100%', 'transform:translateY(0) scale(1,1)')]),
              kf('wkbob', [('0%', f'transform:translateY({p(6)}) scale(1.02,.965)'), ('34%', f'transform:translateY({p(3.4)}) scale(1,.99)'),
                           ('70%,88%', 'transform:translateY(0) scale(1,1)'), ('100%', f'transform:translateY({p(6)}) scale(1.02,.965)')]),
              kf('wksway', [('0%,100%', 'transform:rotate(-2.6deg)'), ('50%', 'transform:rotate(2.6deg)')]),
              kf('wkapp', [('0%', 'transform:translateY(-40px) scale(.3);opacity:0'), ('20%', 'opacity:.7'), ('100%', 'transform:translateY(16px) scale(1.12);opacity:0')]),
              kf('wkshad', [('0%,50%,100%', 'transform:scale(1.06)'), ('30%,80%', 'transform:scale(.88)')]),
              f'.wkl{{animation:wkstep {T}s ease-in-out infinite}}.wkr{{animation:wkstep {T}s ease-in-out -{T / 2}s infinite}}',
              f'.wkb{{animation:wkbob {T / 2}s ease-in-out infinite;transform-origin:{M["cx"]}px {M["ground"]}px}}.wks{{animation:wksway {T}s ease-in-out infinite}}',
              f'.wkp{{transform-box:fill-box;transform-origin:center;animation:wkapp {T * 2}s linear infinite backwards}}',
              f'.wksh{{transform-box:fill-box;transform-origin:center;animation:wkshad {T / 2}s ease-in-out infinite}}']
    c.defs += [f'<radialGradient id="wkgw"><stop offset="0" stop-color="{TANG}" stop-opacity=".30"/><stop offset="1" stop-color="{TANG}" stop-opacity="0"/></radialGradient>']
    rings = ''.join(f'<ellipse class="wkp" style="animation-delay:-{i * T * 2 / 3:.2f}s" cx="{WALK_X}" cy="{WALK_GROUND + 6}" rx="66" ry="9" fill="none" stroke="{TANG}" stroke-width="2"/>' for i in range(3))
    c.add(f'<ellipse class="wksh" cx="{WALK_X}" cy="{WALK_GROUND + 1}" rx="78" ry="11" fill="url(#wkgw)"/>' + rings,
          f'<g transform="translate({tx:.1f} {ty:.1f}) scale({S})">'
          f'<g class="wkl" style="transform-origin:{hl[0]}px {hl[1]}px">{img("legl")}</g>'
          f'<g class="wkr" style="transform-origin:{hr[0]}px {hr[1]}px">{img("legr")}</g>'
          f'<g class="wkb"><g class="wks" style="transform-origin:{M["cx"]}px {hl[1]}px">{img("body")}</g></g></g>')


# ───────────────────────── particle avatar (port of particle-photo.js, optimised for SVG) ─────────────────────────
# The JS version moves 55k particles per frame on a canvas. A README image cannot run JS, so the same idea is baked in:
#  - every cell of the cut-out photo becomes ONE dot coloured from the photo (same sampling + jitter as particle-photo.js)
#  - dots are batched into PG_BANDS x PG_SUBS groups (24) and each GROUP is animated, never each dot  -> 24 animations instead of 6000
#  - the assembly plays once (left -> right sweep, like the JS wipe) and then holds: zero work per frame afterwards
PG_STEP, PG_BANDS, PG_SUBS, PG_COLORS = 2.0, 8, 3, 36


def particle_avatar(c, cx, cy, R):
    from PIL import Image
    import numpy as np
    rnd = random.Random(11)
    src = Image.open(HERO).convert('RGBA').crop((40, 0, 600, 560))                       # same head-and-shoulders crop as the photo
    n = int(2 * R / PG_STEP)
    sm = src.convert('RGBa').resize((n, n), Image.BOX).convert('RGBA')                  # alpha-weighted average colour per cell
    arr = np.asarray(sm); pal_im = Image.fromarray(arr[..., :3]).quantize(PG_COLORS, method=Image.Quantize.MEDIANCUT)
    idx = np.asarray(pal_im); pal = pal_im.getpalette()[:PG_COLORS * 3]
    cols = [hx(pal[i * 3:i * 3 + 3]) for i in range(len(pal) // 3)]
    groups = {}                                                                          # (band, sub) -> colour -> [(x, y)]
    cnt = 0; alld = []
    for j in range(n):
        for i in range(n):
            if arr[j, i, 3] < 90: continue
            x = cx - R + (i + .5) * PG_STEP + rnd.uniform(-.28, .28) * PG_STEP; y = cy - R + (j + .5) * PG_STEP + rnd.uniform(-.28, .28) * PG_STEP
            if math.hypot(x - cx, y - cy) > R - .6: continue
            alld.append((x, y, int(idx[j, i]))); cnt += 1
            if cnt % 4: continue                                                         # only every 4th dot flies in; the rest live in the baked image
            g = (min(PG_BANDS - 1, i * PG_BANDS // n), rnd.randrange(PG_SUBS))
            groups.setdefault(g, {}).setdefault(int(idx[j, i]), []).append((x, y))
    # intro dots fade out once the baked image (all dots in ONE bitmap) has faded in: after ~4 s nothing is left to repaint
    c.css += [kf('pg', [('0%', 'transform:translate(var(--dx),var(--dy)) rotate(var(--r)) scale(var(--s));opacity:0'), ('18%', 'opacity:1'), ('40%', 'transform:none;opacity:1'),
                        ('50%', 'transform:none;opacity:1'), ('62%,100%', 'transform:none;opacity:0')]),
              f'.pg{{transform-origin:{cx}px {cy}px;animation:pg 4.2s cubic-bezier(.16,1,.3,1) var(--d) both}}',
              kf('pu', [('from', 'opacity:0')]), '.pu{opacity:.5;animation:pu 2.2s ease-in-out .8s backwards}',
              kf('pb', [('0%,55%', 'opacity:0')]), '.pb{animation:pb 3.4s ease-in-out .9s backwards}']
    c.defs.append(f'<radialGradient id="pgl"><stop offset=".55" stop-color="{TANG}" stop-opacity=".22"/><stop offset="1" stop-color="{TANG}" stop-opacity="0"/></radialGradient>')
    c.add(f'<circle cx="{cx}" cy="{cy}" r="{R + 30}" fill="url(#pgl)"/>')
    c.add(f'<image class="pu" href="{c.av_photo}" x="{cx - R}" y="{cy - R}" width="{2 * R}" height="{2 * R}" clip-path="url(#av)"/>')   # faint photo under the dots: keeps the likeness
    from PIL import ImageDraw
    Z = 4; im = Image.new('RGBA', (int(2 * R * Z), int(2 * R * Z)), (0, 0, 0, 0)); dr = ImageDraw.Draw(im); rr = PG_STEP * .45 * Z
    for x, y, ci in alld:
        X, Y = (x - cx + R) * Z, (y - cy + R) * Z; dr.ellipse((X - rr, Y - rr, X + rr, Y + rr), fill=cols[ci])
    im = im.resize((int(2 * R * 2), int(2 * R * 2)), Image.LANCZOS); bf = io.BytesIO(); im.save(bf, 'WEBP', quality=85, method=6, alpha_quality=90)
    c.add(f'<image class="pb" href="data:image/webp;base64,{base64.b64encode(bf.getvalue()).decode()}" x="{cx - R}" y="{cy - R}" width="{2 * R}" height="{2 * R}"/>')
    body = ''
    for (bd, sb), per in sorted(groups.items()):
        ang = rnd.uniform(0, math.tau); dist = rnd.uniform(120, 300)
        sty = (f'--dx:{dist * math.cos(ang):.0f}px;--dy:{dist * math.sin(ang):.0f}px;--r:{rnd.randint(-70, 70)}deg;--s:{rnd.uniform(1.1, 1.7):.2f};'
               f'--d:{.1 + bd * .1 + sb * .05:.2f}s')
        paths = ''
        for ci, pts in per.items():
            d, px, py = '', 0, 0
            for k, (x, y) in enumerate(pts):
                x, y = round(x, 1), round(y, 1)
                d += (f'M{x} {y}h0' if k == 0 else f'm{round(x - px, 1)} {round(y - py, 1)}h0'); px, py = x, y
            paths += f'<path stroke="{cols[ci]}" d="{d}"/>'
        body += f'<g class="pg" style="{sty}">{paths}</g>'
    c.add(f'<g fill="none" stroke-width="{PG_STEP * .9:.2f}" stroke-linecap="round">{body}</g>')
    return cnt


# ───────────────────────── 1 · Header ─────────────────────────
def c_header(D):
    c = Card('header', 1280, 460, data=True, label=f'{P["name"]} GitHub profile header'); c.sample = D['sample']
    cx, cy, R = 262, 230, 104; av = D['av']; rnd = random.Random(3)
    c.av_photo = av['photo']
    c.css += ['.scan{opacity:0;animation:scan 1.8s ease-in-out 3.6s both}',
              kf('scan', [('0%', 'transform:translateX(-130px) skewX(-18deg);opacity:0'), ('12%', 'opacity:1'),
                          ('88%', 'transform:translateX(130px) skewX(-18deg);opacity:1'), ('100%', 'transform:translateX(130px) skewX(-18deg);opacity:0')]),
              kf('spin', [('to', 'transform:rotate(360deg)')]), kf('spinr', [('to', 'transform:rotate(-360deg)')]),
              f'.ring{{transform-origin:{cx}px {cy}px;animation:spin 8s linear infinite}}',
              f'.orb{{transform-origin:{cx}px {cy}px;animation:spin 70s linear infinite}}',
              '.ctr{transform-box:fill-box;transform-origin:center;animation:spinr 70s linear infinite}',
              '.bar{stroke-dasharray:1;stroke-dashoffset:0;animation:grow 1.4s ease-out var(--d) both}', kf('grow', [('from', 'stroke-dashoffset:1')]),
              '.dr{stroke-dasharray:1;stroke-dashoffset:0;animation:draw 1.2s ease-out var(--d) both}', kf('draw', [('from', 'stroke-dashoffset:1')]),
              '.pulse{animation:pulse 2s ease-in-out infinite}', kf('pulse', [('0%,100%', 'opacity:1'), ('50%', 'opacity:.3')]),
              '.fu{animation:fu .8s ease-out var(--d) both}', kf('fu', [('from', 'opacity:0;transform:translateY(12px)')]),
              '.blink{animation:blink 1s steps(1) infinite}', kf('blink', [('50%', 'opacity:0')])]
    c.defs += [f'<clipPath id="av"><circle cx="{cx}" cy="{cy}" r="{R}"/></clipPath>',
               '<linearGradient id="rg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FF8A3D"/><stop offset=".5" stop-color="#FFD45C"/><stop offset="1" stop-color="#8FD694"/></linearGradient>',
               '<linearGradient id="sc" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".45"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>']
    # halo of 52 bars (weekly contributions)
    wk = [sum(D['days'].get(d, 0) for d in col) for col in D['grid'][1:]]; mx = max(wk) or 1
    for i, v in enumerate(wk):
        a = math.radians(-90 + i * 360 / 52); l = 5 + 30 * v / mx; r0 = 126
        col = HEAT[min(5, max(1, D['lvl'](round(v / 7)) if v else 0))] if v else HEAT[0]
        c.add(f'<line class="bar" pathLength="1" style="--d:{i * .02:.2f}s" x1="{cx + r0 * math.cos(a):.1f}" y1="{cy + r0 * math.sin(a):.1f}" '
              f'x2="{cx + (r0 + l) * math.cos(a):.1f}" y2="{cy + (r0 + l) * math.sin(a):.1f}" stroke="{col}" stroke-width="4" stroke-linecap="round"/>')
    c.add(f'<circle cx="{cx}" cy="{cy}" r="190" fill="none" stroke="#3A3E45" stroke-width="1.5" stroke-dasharray="3 8"/>')
    orb = ''
    for i, s in enumerate(ORBIT):
        a = math.radians(i * 45 - 90); x, y = cx + 190 * math.cos(a), cy + 190 * math.sin(a)
        orb += f'<g><circle cx="{x:.1f}" cy="{y:.1f}" r="21" fill="#17191C" stroke="{BORDER}"/><g class="ctr">{c.logo(s, x, y, 22, tool_color(s) if s not in ("express",) else TEXT)}</g></g>'
    c.add(f'<g class="orb">{orb}</g>')
    c.add(f'<g class="ring"><circle cx="{cx}" cy="{cy}" r="{R + 7}" fill="none" stroke="url(#rg)" stroke-width="5" stroke-dasharray="320 80" stroke-linecap="round"/></g>')
    c.add(f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="#17191C"/>')
    particle_avatar(c, cx, cy, R)
    c.add(f'<g clip-path="url(#av)"><rect class="scan" x="{cx - 20}" y="{cy - R}" width="40" height="{2 * R}" fill="url(#sc)"/></g>')
    bw = c.tw(P['status'], 'm', 13) + 40
    c.add(f'<g class="fu" style="--d:1.2s"><rect x="{cx + 62}" y="{cy + 112}" width="{bw:.0f}" height="30" rx="15" fill="#17191C" stroke="{BORDER}"/>'
          f'<circle class="pulse" cx="{cx + 78}" cy="{cy + 127}" r="4.5" fill="{SAGE}"/>{c.T(cx + 90, cy + 132, P["status"], "m", 13, TEXT)}</g>')
    X = 580
    c.add(c.T(X, 78, '~/github $ whoami', 'm', 18, MUTED))
    c.add(f'<g class="fu" style="--d:.2s">{c.T(X, 160, D["name"] if D["name"] else P["name"], "b8", 70, TEXT)}</g>')
    # typewriter, 4 roles, 20s loop
    TT = 20; ty = 232
    for i, role in enumerate(P['roles']):
        w = c.tw(role, 'm', 28); n = len(role); a = i * 25; e = a + 9
        c.defs.append(f'<clipPath id="cp{i}"><rect class="tw{i}" x="{X}" y="{ty - 30}" width="{w + 4:.0f}" height="44"/></clipPath>')
        win = [('0%', 'opacity:0')] if a else []
        c.css += [kf(f'ro{i}', win + [(pct(a + .01), 'opacity:0'), (pct(a + .2), 'opacity:1'), (pct(a + 23), 'opacity:1'), (pct(a + 24), 'opacity:0'), ('100%', 'opacity:0')]),
                  f'.rl{i}{{opacity:{1 if i == 0 else 0};animation:ro{i} {TT}s linear infinite both}}',
                  kf(f'tw{i}', [('0%', f'transform:scaleX(0)'), (pct(a), f'transform:scaleX(0);animation-timing-function:steps({n},end)'), (pct(e), 'transform:scaleX(1)'), ('100%', 'transform:scaleX(1)')]),
                  f'.tw{i}{{transform-box:fill-box;transform-origin:left center;animation:tw{i} {TT}s infinite both}}',
                  kf(f'cu{i}', [('0%', 'transform:translateX(0)'), (pct(a), f'transform:translateX(0);animation-timing-function:steps({n},end)'), (pct(e), f'transform:translateX({w:.1f}px)'), ('100%', f'transform:translateX({w:.1f}px)')]),
                  f'.cu{i}{{animation:cu{i} {TT}s infinite both}}']
        c.add(f'<g class="rl{i}"><g clip-path="url(#cp{i})">{c.T(X, ty, role, "m", 28, TANG)}</g>'
              f'<g class="cu{i}"{" style=\"transform:translateX(" + format(w, ".1f") + "px)\"" if i == 0 else ""}><rect class="blink" x="{X + 2}" y="{ty - 25}" width="15" height="31" fill="{TANG}"/></g></g>')
    ic = {'pin': 'M0 -9 C-6 -9 -9 -5 -9 -1 C-9 5 0 12 0 12 C0 12 9 5 9 -1 C9 -5 6 -9 0 -9Z M0 -4 a3 3 0 1 0 .01 0',
          'cap': 'M-12 -4 L0 -10 L12 -4 L0 2Z M-7 0 V6 C-3 9 3 9 7 6 V0',
          'sprout': 'M0 11 V0 M0 0 C-8 0 -10 -6 -10 -9 C-3 -9 0 -5 0 0 M0 -3 C0 -9 4 -12 10 -12 C10 -6 6 -3 0 -3'}
    for i, (k, t) in enumerate([('pin', P['location']), ('cap', P['college']), ('sprout', 'Learning: ' + P['learning'])]):
        y = 290 + i * 36
        c.add(f'<g class="fu" style="--d:{.6 + i * .2:.1f}s"><g transform="translate({X + 12} {y - 7})"><path class="dr" pathLength="1" style="--d:{.8 + i * .2:.1f}s" d="{ic[k]}" fill="none" stroke="{TANG}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></g>'
              f'{c.T(X + 38, y, t, "b5", 21, MUTED)}</g>')
    for i, (v, l, col) in enumerate([(fmt(D['followers']), 'followers', TANG), (fmt(D['stars']), 'stars', BUTTER), (str(D['repos']), 'repos', SAGE), (fmt(D['year_total']), 'contributions / yr', BLUSH)]):
        x = X + i * 165
        c.add(f'<g class="fu" style="--d:{1 + i * .15:.2f}s">{c.T(x, 418, v, "b8", 38, col)}{c.T(x, 442, l, "m", 13, MUTED)}</g>')
    walker(c)
    return c


# ───────────────────────── 2 · About (chat) ─────────────────────────
def c_about(D):
    qa = P['chat']; msgs = [m for pair in qa for m in pair]
    c = Card('about', 860, 100 + 8 * 62 + 24, label='About me as a chat'); TT = 22; av = D['av']
    c.defs.append('<clipPath id="ma"><circle cx="64" cy="46" r="26"/></clipPath>')
    c.add(f'<image href="{av["mini"]}" x="38" y="20" width="52" height="52" clip-path="url(#ma)"/><circle cx="64" cy="46" r="26" fill="none" stroke="{BORDER}"/>')
    c.add(f'<circle class="pulse" cx="86" cy="66" r="7" fill="{SAGE}" stroke="{BG}" stroke-width="3"/>')
    c.add(c.T(108, 44, P['name'], 'b8', 24) + c.T(108, 68, 'online · usually replies in a commit', 'm', 14, SAGE))
    c.add(f'<line x1="0" x2="860" y1="92" y2="92" stroke="{BORDER}"/>')
    c.css += ['.pulse{animation:pulse 2s ease-in-out infinite}', kf('pulse', [('0%,100%', 'opacity:1'), ('50%', 'opacity:.35')]),
              '.dot{animation:bn .9s ease-in-out infinite}', kf('bn', [('0%,60%,100%', 'transform:translateY(0)'), ('30%', 'transform:translateY(-6px)')]),
              '.bb{transform-box:fill-box;transform-origin:center bottom}']
    for k, m in enumerate(msgs):
        right = k % 2 == 1; w = c.tw(m, 'b5', 20) + 44; y = 112 + k * 62
        x = 860 - 40 - w if right else 40; t = 1.3 + k * 2.55; a = t / TT * 100; s0 = (t - 1.15) / TT * 100
        c.css += [kf(f'b{k}', [('0%', 'opacity:0;transform:translateY(10px) scale(.94)'), (pct(a), 'opacity:0;transform:translateY(10px) scale(.94)'), (pct(a + 1.2), 'opacity:1;transform:none'),
                               ('94%', 'opacity:1;transform:none'), ('98%,100%', 'opacity:0;transform:none')]),
                  f'.m{k}{{animation:b{k} {TT}s ease-out infinite both}}',
                  kf(f'i{k}', [('0%', 'opacity:0'), (pct(s0), 'opacity:0'), (pct(s0 + .5), 'opacity:1'), (pct(a - .3), 'opacity:1'), (pct(a), 'opacity:0'), ('100%', 'opacity:0')]),
                  f'.t{k}{{opacity:0;animation:i{k} {TT}s linear infinite both}}']
        fill, tc = (TANG, BG) if right else ('#26292E', TEXT)
        c.add(f'<g class="m{k} bb"><rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="46" rx="18" fill="{fill}"/>{c.T(x + 22, y + 30, m, "b5", 20, tc)}</g>')
        ix = 860 - 40 - 76 if right else 40
        c.add(f'<g class="t{k}"><rect x="{ix}" y="{y + 6}" width="76" height="34" rx="17" fill="{mix(TANG, BG, .55) if right else "#1C1E22"}"/>'
              + ''.join(f'<circle class="dot" style="animation-delay:{j * .15}s" cx="{ix + 24 + j * 14}" cy="{y + 23}" r="3.6" fill="{MUTED}"/>' for j in range(3)) + '</g>')
    return c


# ───────────────────────── 2b · ID card (lanyard) ─────────────────────────
def c_id(D):
    c = Card('idcard', 420, 620, label=f'{P["name"]} developer ID card on a swinging lanyard'); av = D['av']
    c.defs += [f'<linearGradient id="st" x1="0" x2="1"><stop offset="0" stop-color="{TANG}"/><stop offset="1" stop-color="{BUTTER}"/></linearGradient>',
               '<linearGradient id="cg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#1F2227"/><stop offset="1" stop-color="#121315"/></linearGradient>',
               f'<linearGradient id="idr" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{TANG}"/><stop offset=".5" stop-color="{BUTTER}"/><stop offset="1" stop-color="{SAGE}"/></linearGradient>',
               '<linearGradient id="shn" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".3"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>',
               '<clipPath id="idav"><circle cx="95" cy="78" r="40"/></clipPath>', '<clipPath id="idcl"><rect width="190" height="260" rx="18"/></clipPath>']
    rnd = random.Random(11); x = 0; bars = ''
    while x < 126:
        w = rnd.choice([1, 1, 2, 3]); bars += f'<rect x="{x}" y="0" width="{w}" height="30"/>'; x += w + rnd.choice([1, 2, 3])
    card = ('<rect width="190" height="260" rx="18" fill="url(#cg)" stroke="#3A3E45" stroke-width="1.5"/>'
            + c.T(95, 28, 'DEVELOPER ID', 'm', 10, MUTED, 'middle', 'letter-spacing="2"')
            + '<circle cx="95" cy="78" r="46" fill="url(#idr)"/><circle cx="95" cy="78" r="40" fill="#17191C"/>'
            + f'<image href="{av["mini"]}" x="55" y="38" width="80" height="80" clip-path="url(#idav)"/>'
            + c.T(95, 148, P['name'], 'b8', 21, TEXT, 'middle') + c.T(95, 168, P['roles'][0], 'm', 11, TANG, 'middle') + c.T(95, 186, '@' + P['login'], 'm', 11, SAGE, 'middle')
            + f'<g transform="translate(32 208)" fill="{TEXT}" opacity=".85">{bars}</g>'
            + '<g clip-path="url(#idcl)"><rect x="-40" y="0" width="60" height="260" fill="url(#shn)" transform="skewX(-20)">'
            + sm('<animateTransform attributeName="transform" type="translate" values="-40,0;260,0" dur="3s" repeatCount="indefinite" additive="sum"/>') + '</rect></g>')
    strap = ('<rect x="-16" y="0" width="32" height="150" fill="url(#st)"/>'
             + f'<g transform="rotate(90)">{c.T(75, 4, "RAJESH S · MERN", "m", 10, BG, "middle", "opacity=\".75\" letter-spacing=\"1\"")}</g>'
             + '<circle cx="0" cy="152" r="10" fill="#D9D9D9" stroke="#8A8A8A" stroke-width="2"/><rect x="-6" y="150" width="12" height="18" rx="4" fill="#C7C7C7" stroke="#8A8A8A"/>')
    sway = '<g>' + sm('<animateTransform attributeName="transform" type="rotate" values="0;2.5;-2.5;0" dur="3.4s" begin="3.2s" repeatCount="indefinite"/>') + strap + f'<g transform="translate(-95 168)">{card}</g></g>'
    swing = '<g>' + sm('<animateTransform attributeName="transform" type="rotate" values="0;10;-9;7;-5;3;-2;0" keyTimes="0;0.14;0.28;0.42;0.57;0.71;0.85;1" dur="1.6s" begin="1.6s" fill="freeze"/>') + sway + '</g>'
    drop = '<g>' + sm('<animateTransform attributeName="transform" type="translate" values="0,-260;0,0;0,0" keyTimes="0;0.35;1" dur="1.6s" fill="freeze"/>') + swing + '</g>'
    c.add(f'<rect x="190" y="0" width="40" height="12" rx="4" fill="#2A2D33"/><g transform="translate(210 12) scale(1.28)">{drop}</g>')
    c.add(c.T(210, 596, 'valid until the last commit', 'm', 12, MUTED, 'middle'))
    return c


# ───────────────────────── 3 · Tech stack (orbit rings, port of orbit-skills.js) ─────────────────────────
GOLD, GOLD_HI = '#E6B93C', '#FFF1A8'
ORBITS = [  # title, keys, radius, item size, direction, start angle   (same numbers as orbit-skills.js)
    ('OUTER · FRONTEND', ['javascript', 'typescript', 'html5', 'css', 'react', 'nextdotjs', 'redux', 'axios', 'tailwindcss', 'bootstrap'], 248, 58, 1, -90),
    ('MIDDLE · BACKEND & DATABASE', ['nodedotjs', 'express', 'jsonwebtokens', 'mongodb', 'mongoose', 'mysql', 'redis', 'git', 'github', 'githubactions', 'postman', 'vercel'], 172, 50, -1, -60),
    ('INNER · TOOLS & AI', ['cursor', 'codex', 'claude', 'googlegemini', 'githubcopilot', 'antigravity'], 98, 44, 1, -30)]


def c_stack(D):
    """3 concentric rings. Only 3 ring rotations + 28 counter-rotations (plain CSS, no SMIL, no filters, no gradients per item)."""
    n_tools = sum(len(o[1]) for o in ORBITS)
    c = Card('stack', 1280, 620, label='Tech stack on three orbiting rings')
    cx, cy, DUR = 930, 322, 17
    c.add(c.T(40, 46, 'Tech Stack', 'b8', 28) + c.T(1240, 44, f'{n_tools} tools · 3 orbits', 'm', 13, MUTED, 'end'))
    c.css += [kf('spin', [('to', 'transform:rotate(360deg)')]), kf('spinr', [('to', 'transform:rotate(-360deg)')]),
              f'.o{{transform-origin:{cx}px {cy}px}}.o1{{animation:spin {DUR}s linear infinite}}.o2{{animation:spinr {DUR}s linear infinite}}',
              f'.i{{transform-box:fill-box;transform-origin:center}}.i1{{animation:spinr {DUR}s linear infinite}}.i2{{animation:spin {DUR}s linear infinite}}']
    c.defs.append(f'<linearGradient id="gd" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{GOLD_HI}"/><stop offset="1" stop-color="{GOLD}"/></linearGradient>')
    ring_svg = ''
    for title, keys, rad, sz, dirn, st in ORBITS:
        ring_svg += f'<circle cx="{cx}" cy="{cy}" r="{rad}" fill="none" stroke="{GOLD}" stroke-opacity=".3" stroke-dasharray="5 5"/>'
    items = ''
    for oi, (title, keys, rad, sz, dirn, st) in enumerate(ORBITS):
        cls = 1 if dirn > 0 else 2
        g = ''
        for k, key in enumerate(keys):
            ic = OICONS[key]; a = math.radians(st + 360 * k / len(keys)); x, y = cx + rad * math.cos(a), cy + rad * math.sin(a)
            col = '#FFFFFF' if ic['dim'] else '#' + ic['hex']; z = sz * .54 / 24
            g += (f'<g transform="translate({x:.1f} {y:.1f})"><g class="i i{cls}"><circle r="{sz / 2}" fill="#181610" stroke="{GOLD}" stroke-opacity=".4"/>'
                  f'<path transform="translate({-12 * z:.2f} {-12 * z:.2f}) scale({z:.4f})" d="{ic["path"]}" fill="{col}"{" fill-rule=\"evenodd\"" if ic["eo"] else ""}/></g></g>')
        items += f'<g class="o o{cls}">{g}</g>'
    c.add(ring_svg + items)
    c.add(f'<circle cx="{cx}" cy="{cy}" r="46" fill="#15130C" stroke="{GOLD}" stroke-opacity=".35"/>'
          + c.T(cx, cy + 6, 'MERN', 'b8', 18, 'url(#gd)', 'middle', extra='letter-spacing="2.5"'))
    # legend: names of every tool, grouped by ring (SVG cannot show hover tooltips)
    y = 112
    for title, keys, *_ in ORBITS:
        c.add(c.T(40, y, title, 'm', 13, GOLD, extra='letter-spacing="2"'))
        lines = c.wrap(' · '.join(OICONS[k]['label'].replace(' (ES6+)', '') for k in keys), 'b5', 19, 500, lines=4)
        for li, ln in enumerate(lines): c.add(c.T(40, y + 30 + li * 28, ln, 'b5', 19, MUTED))
        y += 30 + len(lines) * 28 + 34
    return c


# ───────────────────────── 4a · Stats (iso bars + coin) ─────────────────────────
def c_stats(D):
    c = Card('stats', 630, 460, data=True, label='GitHub stats'); c.sample = D['sample']
    c.add(c.T(32, 46, 'GitHub Stats', 'b8', 26) + c.T(32, 68, 'log-scaled · isometric', 'm', 12, MUTED))
    items = [('stars', D['stars'], BUTTER), ('commits', D['commits'], TANG), ('PRs', D['prs'], SAGE), ('issues', D['issues'], BLUSH), ('contrib to', D['contributed'], TANG)]
    mx = math.log1p(max(v for _, v, _ in items)) or 1; fy = 350; a = 24
    c.css += ['.gr{animation:gr 8s cubic-bezier(.2,.8,.2,1) var(--d) infinite both}',
              kf('gr', [('0%', 'transform:scaleY(.02)'), ('14%,88%', 'transform:scaleY(1)'), ('96%,100%', 'transform:scaleY(.02)')]),
              '.pop{animation:pop 8s ease-out var(--d) infinite both}', kf('pop', [('0%,12%', 'opacity:0;transform:translateY(14px)'), ('18%,88%', 'opacity:1;transform:none'), ('94%,100%', 'opacity:0;transform:translateY(14px)')]),
              '.coin{transform-origin:505px 190px;animation:flip 12s ease-in-out infinite}',
              kf('flip', [('0%', 'transform:scaleX(.03)'), ('5%,45%', 'transform:scaleX(1)'), ('50%', 'transform:scaleX(.03)'), ('55%,95%', 'transform:scaleX(1)'), ('100%', 'transform:scaleX(.03)')]),
              '.fa{animation:fa 12s steps(1) infinite}', kf('fa', [('0%', 'opacity:1'), ('50%', 'opacity:0'), ('100%', 'opacity:1')]),
              '.fb{animation:fb 12s steps(1) infinite}', kf('fb', [('0%', 'opacity:0'), ('50%', 'opacity:1'), ('100%', 'opacity:0')])]
    c.add(f'<path d="M30 {fy + 14} L{30 + 340} {fy + 14}" stroke="{BORDER}" stroke-width="2"/>')
    for i, (lbl, v, col) in enumerate(items):
        x = 66 + i * 68; h = 36 + 190 * math.log1p(v) / mx; top = fy - h
        L, Rr, Tp = mix(col, '#000', .38), mix(col, '#000', .58), mix(col, '#fff', .25)
        c.add(f'<g class="gr" style="--d:{i * .15:.2f}s;transform-origin:{x}px {fy}px">'
              f'<path d="M{x - a} {top} L{x} {top + a / 2} L{x} {fy + a / 2} L{x - a} {fy}Z" fill="{L}"/>'
              f'<path d="M{x} {top + a / 2} L{x + a} {top} L{x + a} {fy} L{x} {fy + a / 2}Z" fill="{Rr}"/>'
              f'<path d="M{x} {top - a / 2} L{x + a} {top} L{x} {top + a / 2} L{x - a} {top}Z" fill="{Tp}"/></g>')
        c.add(f'<g class="pop" style="--d:{i * .15:.2f}s">{c.T(x, top - a / 2 - 10, fmt(v), "b8", 20, col, "middle")}</g>')
        c.add(c.T(x, fy + 38, lbl, 'm', 12, MUTED, 'middle'))
    cx, cy = 505, 190
    c.defs += ['<radialGradient id="gold" cx=".35" cy=".3" r=".9"><stop offset="0" stop-color="#FFF1B8"/><stop offset=".5" stop-color="#E2B33F"/><stop offset="1" stop-color="#8A6414"/></radialGradient>']
    c.add(f'<circle cx="{cx}" cy="{cy + 9}" r="66" fill="#7A5810"/><g class="coin"><circle cx="{cx}" cy="{cy}" r="66" fill="url(#gold)"/>'
          f'<circle cx="{cx}" cy="{cy}" r="54" fill="none" stroke="#fff" stroke-opacity=".4" stroke-width="2"/>'
          f'<g class="fa">{c.T(cx + 1.5, cy + 22.5, D["rank"], "b8", 62, "#FFF3C4", "middle")}{c.T(cx, cy + 21, D["rank"], "b8", 62, "#5A3F08", "middle")}</g>'
          f'<g class="fb">{c.T(cx, cy + 12, fmt(D["points"]), "b8", 40, "#5A3F08", "middle")}{c.T(cx, cy + 34, "score", "m", 14, "#5A3F08", "middle")}</g></g>')
    c.add(c.T(cx, 300, 'RANK', 'm', 13, MUTED, 'middle', 'letter-spacing="3"'))
    return c


# ───────────────────────── 4b · Languages (3D donut) ─────────────────────────
def c_langs(D):
    c = Card('langs', 630, 460, data=True, label='Most used languages'); c.sample = D['sample']
    c.add(c.T(32, 46, 'Most Used Languages', 'b8', 26) + c.T(32, 68, 'by bytes of code', 'm', 12, MUTED))
    L = D['langs'][:5]; oth = sum(b for _, b in D['langs'][5:])
    if oth: L.append(('Other', oth))
    tot = sum(b for _, b in L) or 1; cols = [TANG, BUTTER, SAGE, BLUSH, '#D9A066', '#9C8F7A']
    cx, cy, rx, ry, dep, hole = 185, 215, 130, 64, 28, .56
    P_ = lambda s, a: (cx + rx * s * math.cos(a), cy + ry * s * math.sin(a))
    def wall(s, lo, hi, col):
        (x0, y0), (x1, y1) = P_(s, lo), P_(s, hi)
        return (f'<path d="M{x0:.1f} {y0:.1f} A{rx * s:.1f} {ry * s:.1f} 0 0 1 {x1:.1f} {y1:.1f} L{x1:.1f} {y1 + dep:.1f} '
                f'A{rx * s:.1f} {ry * s:.1f} 0 0 0 {x0:.1f} {y0 + dep:.1f}Z" fill="{col}"/>')
    c.css += ['.sl{animation:sl 12s cubic-bezier(.3,1.4,.5,1) var(--d) infinite both}',
              kf('sl', [('0%', 'transform:translateY(-60px);opacity:0'), ('10%', 'transform:none;opacity:1'), ('90%', 'transform:none;opacity:1'), ('97%,100%', 'transform:translateY(-60px);opacity:0')]),
              '.lf{animation:lf 12s ease-in-out infinite}', kf('lf', [('0%,40%', 'transform:none'), ('50%,70%', 'transform:translateY(-12px)'), ('80%,100%', 'transform:none')])]
    a0 = -math.pi / 2; slices = []
    for i, (n, b) in enumerate(L):
        a1 = a0 + 2 * math.pi * b / tot; col = cols[i % 6]; g = ''
        for lo, hi, s, f in [(max(a0, math.pi), min(a1, 1.5 * math.pi), hole, .5), (max(a0, -math.pi / 2), min(a1, 0), hole, .5)]:
            if hi > lo + .001: g += wall(s, lo, hi, mix(col, '#000', .7))
        lo, hi = max(a0, 0), min(a1, math.pi)
        if hi > lo + .001: g += wall(1, lo, hi, mix(col, '#000', .5))
        (ox0, oy0), (ox1, oy1), (ix1, iy1), (ix0, iy0) = P_(1, a0), P_(1, a1), P_(hole, a1), P_(hole, a0); lg = 1 if a1 - a0 > math.pi else 0
        g += (f'<path d="M{ox0:.1f} {oy0:.1f} A{rx} {ry} 0 {lg} 1 {ox1:.1f} {oy1:.1f} L{ix1:.1f} {iy1:.1f} A{rx * hole:.1f} {ry * hole:.1f} 0 {lg} 0 {ix0:.1f} {iy0:.1f}Z" '
              f'fill="{col}" stroke="{BG}" stroke-width="1.5"/>')
        slices.append(f'<g class="sl" style="--d:{i * .15:.2f}s"><g class="{"lf" if i == 0 else ""}">{g}</g></g>'); a0 = a1
    c.add(''.join(slices))
    for i, (n, b) in enumerate(L):
        y = 150 + i * 44
        c.add(f'<circle cx="372" cy="{y - 7}" r="6" fill="{cols[i % 6]}"/>{c.T(390, y, n, "b7", 20)}{c.T(598, y, f"{100 * b / tot:.1f}%", "m", 16, MUTED, "end")}')
    return c


# ───────────────────────── 5 · Streak ─────────────────────────
def c_streak(D):
    c = Card('streak', 1280, 290, data=True, label='Contribution streaks'); c.sample = D['sample']
    cur, longest = D['current'], D['longest']
    c.css += ['.fl{transform-box:fill-box;transform-origin:center bottom;animation:fl 1.1s ease-in-out infinite alternate}',
              kf('fl', [('from', 'transform:scale(1,1) rotate(-2deg)'), ('to', 'transform:scale(.93,1.1) rotate(2deg)')]),
              f'.rp{{animation:rp 2.4s ease-out both}}', '.fu{animation:fu .8s ease-out var(--d) both}', kf('fu', [('from', 'opacity:0;transform:translateY(12px)')])]
    pr = min(100, 100 * cur[0] / max(1, longest[0]))
    c.css.append(kf('rp', [('from', 'stroke-dasharray:0 100')]))
    rng = lambda a, b: f'{fdate(a)} – {fdate(b)}' if a else '—'
    for x in (427, 853): c.add(f'<line x1="{x}" x2="{x}" y1="40" y2="250" stroke="{BORDER}"/>')
    c.add(f'<g class="fu" style="--d:.1s">{c.T(213, 140, fmt(D["total"]) if D["total"] > 9999 else str(D["total"]), "b8", 72, BUTTER, "middle")}{c.T(213, 190, "Total Contributions", "b7", 21, TEXT, "middle")}{c.T(213, 220, f"{fdate(D["first"])} – Today", "m", 13, MUTED, "middle")}</g>')
    c.add(f'<g class="fu" style="--d:.3s"><circle cx="640" cy="128" r="62" fill="none" stroke="#1C1E22" stroke-width="9"/>'
          f'<circle class="rp" cx="640" cy="128" r="62" fill="none" stroke="{TANG}" stroke-width="9" stroke-linecap="round" pathLength="100" stroke-dasharray="{pr:.1f} 100" transform="rotate(-90 640 128)"/>'
          f'<circle cx="640" cy="64" r="22" fill="{BG}"/><g transform="translate(640 66) scale(.62)"><path class="fl" d="M0,-34 C10,-18 22,-10 22,6 C22,20 12,30 0,30 C-12,30 -22,20 -22,6 C-22,-2 -16,-8 -12,-14 C-10,-6 -6,-2 -2,-4 C-4,-16 -2,-26 0,-34Z" fill="{TANG}"/>'
          f'<path class="fl" d="M0,-6 C6,2 12,6 12,14 C12,22 6,28 0,28 C-6,28 -12,22 -12,14 C-12,8 -6,6 0,-6Z" fill="{BUTTER}"/></g>'
          f'{c.T(640, 146, str(cur[0]), "b8", 52, TEXT, "middle")}{c.T(640, 222, "Current Streak", "b7", 21, TANG, "middle")}{c.T(640, 250, rng(cur[1], cur[2]) if cur[0] else "start one today", "m", 13, MUTED, "middle")}</g>')
    c.add(f'<g class="fu" style="--d:.5s">{c.T(1067, 140, str(longest[0]), "b8", 72, SAGE, "middle")}{c.T(1067, 190, "Longest Streak", "b7", 21, TEXT, "middle")}{c.T(1067, 220, rng(longest[1], longest[2]), "m", 13, MUTED, "middle")}</g>')
    return c


# ───────────────────────── 6 · Contribution Tetris ─────────────────────────
def c_tetris(D):
    c = Card('tetris', 1280, 415, data=True, label='Contribution Tetris: the last year of contributions'); c.sample = D['sample']
    pitch, sz = 21, 17; gx, gy = 96, 172; gw = 53 * pitch; W = 52 * pitch
    c.add(c.T(40, 46, 'Contribution Tetris', 'b8', 28) + c.T(1240, 44, f'{D["year_total"]} contributions in the last year', 'm', 14, MUTED, 'end'))
    c.css += ['.col{animation:cell 16s cubic-bezier(.3,1.2,.5,1) var(--d) infinite both}',
              kf('cell', [('0%', 'transform:translateY(-34px) scale(1);opacity:0'), ('1%', 'opacity:1'), ('4%', 'transform:translateY(0) scale(1)'), ('5.5%', 'transform:translateY(-6px) scale(1)'),
                          ('7%', 'transform:translateY(0) scale(1)'), ('78%', 'transform:translateY(0) scale(1);opacity:1'), ('85%', 'transform:translateY(0) scale(1.35);opacity:1'),
                          ('91%,100%', 'transform:translateY(0) scale(0);opacity:0')]),
              f'.crane{{animation:crane 16s linear infinite}}',
              kf('crane', [('0%', 'transform:translateX(0)'), ('32.5%', f'transform:translateX({W}px)'), ('36%', f'transform:translateX({W}px)'), ('42%,100%', 'transform:translateX(0)')]),
              '.swing{transform-box:fill-box;transform-origin:center top;animation:sw 1.2s ease-in-out infinite alternate}', kf('sw', [('from', 'transform:rotate(-1.5deg)'), ('to', 'transform:rotate(1.5deg)')]),
              '.sweep{opacity:0;animation:swp 16s ease-in-out infinite}',
              kf('swp', [('0%,46%', 'transform:translateX(-200px) skewX(-20deg);opacity:0'), ('47%', 'opacity:1'), ('68%', 'transform:translateX(1280px) skewX(-20deg);opacity:1'), ('70%,100%', 'transform:translateX(1280px) skewX(-20deg);opacity:0')]),
              '.tip{animation:tip 16s ease-out infinite both}', kf('tip', [('0%,44%', 'opacity:0'), ('48%,72%', 'opacity:1'), ('77%,100%', 'opacity:0')]),
              '.today{animation:td 1.4s ease-in-out infinite}', kf('td', [('0%,100%', 'opacity:1'), ('50%', 'opacity:.2')])]
    c.defs.append('<linearGradient id="sw" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    cells, mask, best = [], [], (-1, None)
    last_month = None
    for col, days in enumerate(D['grid']):
        if (days[0].month != last_month and days[0].day <= 7 or col == 0) and not (col == 0 and D['grid'][1][0].month != days[0].month):
            c.add(c.T(gx + col * pitch, gy - 10, f'{days[0]:%b}', 'm', 12, MUTED)); last_month = days[0].month
        colc = []
        for r, d in enumerate(days):
            n = D['cnt'](d)
            if n is None: continue
            x, y = gx + col * pitch, gy + r * pitch
            colc.append(f'<rect x="{x}" y="{y}" width="{sz}" height="{sz}" rx="4" fill="{HEAT[D["lvl"](n)]}"/>')
            mask.append(f'<rect x="{x}" y="{y}" width="{sz}" height="{sz}" rx="4"/>')
            if n > best[0]: best = (n, (x, y, d))
            if d == D['today']: today = (x, y)
        cells.append(f'<g class="col" style="--d:{col * .1:.1f}s;transform-origin:{gx + col * pitch + sz / 2}px {gy + 3.5 * pitch}px">' + ''.join(colc) + '</g>')
    for r, nm in ((1, 'Mon'), (3, 'Wed'), (5, 'Fri')): c.add(c.T(gx - 12, gy + r * pitch + 13, nm, 'm', 11, MUTED, 'end'))
    c.add(f'<rect x="{gx - 6}" y="76" width="{gw + 6}" height="6" rx="3" fill="#2A2D33"/>' + ''.join(f'<rect x="{gx + i * pitch * 4}" y="76" width="2" height="6" fill="#3A3E45"/>' for i in range(14)))
    c.add(f'<g class="crane"><g transform="translate({gx + sz / 2 - 10} 0)"><rect x="0" y="66" width="20" height="18" rx="3" fill="{BUTTER}"/><rect x="3" y="84" width="14" height="4" fill="#B8922F"/>'
          f'<g class="swing"><line x1="10" y1="88" x2="10" y2="112" stroke="#6F6A60" stroke-width="2"/><path d="M3 112 H17 M3 112 L1 124 M17 112 L19 124" stroke="{BUTTER}" stroke-width="3" fill="none" stroke-linecap="round"/>'
          f'<rect x="1.5" y="121" width="{sz}" height="{sz}" rx="4" fill="{TANG}" transform="translate(0 -9)"/></g></g></g>')
    c.add(''.join(cells))
    c.defs.append(f'<clipPath id="cm"><rect x="{gx - 2}" y="{gy - 2}" width="{gw}" height="{7 * pitch}" rx="6"/></clipPath>')
    c.add(f'<g clip-path="url(#cm)"><rect class="sweep" x="{gx - 150}" y="{gy - 4}" width="120" height="{7 * pitch + 6}" fill="url(#sw)"/></g>')
    c.add(f'<rect class="today" x="{today[0] - 2}" y="{today[1] - 2}" width="{sz + 4}" height="{sz + 4}" rx="5" fill="none" stroke="{TEXT}" stroke-width="1.5"/>')
    n, (bx, by, bd) = best; txt = f'{bd:%b} {bd.day} · {n} contributions'; tw_ = c.tw(txt, 'm', 13) + 28
    tx = max(20, min(1280 - 20 - tw_, bx + sz / 2 - tw_ / 2)); ty = gy + 7 * pitch + 8
    c.add(f'<g class="tip"><path d="M{bx + sz / 2 - 6} {ty} l6 -6 l6 6Z" fill="{TANG}"/><rect x="{tx:.1f}" y="{ty}" width="{tw_:.1f}" height="28" rx="9" fill="{TANG}"/>{c.T(tx + 14, ty + 19, txt, "m", 13, BG)}</g>')
    ly = gy + 7 * pitch + 58
    c.add(c.T(gx, ly + 10, 'Less', 'm', 12, MUTED) + ''.join(f'<rect x="{gx + 38 + i * 22}" y="{ly}" width="{sz}" height="{sz}" rx="4" fill="{HEAT[i]}"/>' for i in range(6)) + c.T(gx + 38 + 6 * 22 + 6, ly + 10, 'More', 'm', 12, MUTED))
    return c


# ───────────────────────── 9 · Achievements ─────────────────────────
GLYPH = {'Starstruck': ('f', 'M0 -11 L3.2 -3.6 L11 -3 L5 2.2 L6.8 10 L0 5.8 L-6.8 10 L-5 2.2 L-11 -3 L-3.2 -3.6Z'),
         'Quickdraw': ('f', 'M3 -12 L-7 1 H-1 L-3 12 L8 -3 H2Z'), 'Pull Shark': ('f', 'M-9 10 C-4 4 -2 -4 0 -11 C3 -4 8 2 10 10 C4 6 -2 6 -9 10Z'),
         'Heart On Your Sleeve': ('f', 'M0 9 C-14 -1 -9 -11 -3 -8 C-1 -7 0 -5 0 -5 C0 -5 1 -7 3 -8 C9 -11 14 -1 0 9Z'),
         'Public Sponsor': ('f', 'M0 9 C-14 -1 -9 -11 -3 -8 C-1 -7 0 -5 0 -5 C0 -5 1 -7 3 -8 C9 -11 14 -1 0 9Z'),
         'Arctic Code Vault Contributor': ('s', 'M0 -11 V11 M-9.5 -5.5 L9.5 5.5 M-9.5 5.5 L9.5 -5.5'),
         'Pair Extraordinaire': ('s', 'M-1 0 a7 7 0 1 0 -14 0 a7 7 0 1 0 14 0 M15 0 a7 7 0 1 0 -14 0 a7 7 0 1 0 14 0'),
         'Galaxy Brain': ('s', 'M0 0 m-9 0 a9 9 0 1 0 18 0 a9 9 0 1 0 -18 0 M-4 -2 C-1 -6 3 -5 4 -1 C5 3 0 5 -2 3'),
         'YOLO': ('s', 'M-10 0 H8 M2 -7 L9 0 L2 7'), '_': ('f', 'M0 -11 L10 0 L0 11 L-10 0Z')}


def c_ach(D):
    ach = D['ach']; c = Card('ach', 1280, 300, data=True, label='GitHub achievements'); c.sample = D['sample'] or D['ach_sample']
    c.add(c.T(40, 46, 'GitHub Achievements', 'b8', 28) + c.T(1240, 44, f'{len(ach)} unlocked', 'm', 14, MUTED, 'end'))
    c.defs.append('<linearGradient id="hx" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#23262B"/><stop offset="1" stop-color="#15171A"/></linearGradient>')
    c.css += ['.hb{transform-box:fill-box;transform-origin:center;animation:hb 8s ease-out var(--d) infinite both}',
              kf('hb', [('0%', 'transform:rotate(-200deg) scale(0,0);opacity:0'), ('8%', 'transform:rotate(0) scale(1.12,1.12);opacity:1'), ('11%', 'transform:rotate(0) scale(1,1)'), ('60%', 'transform:rotate(0) scale(1,1)'),
                          ('64%', 'transform:rotate(0) scale(.02,1)'), ('68%', 'transform:rotate(0) scale(1,1)'), ('96%', 'transform:rotate(0) scale(1,1);opacity:1'), ('99%,100%', 'transform:rotate(0) scale(1,1);opacity:0')])]
    n = max(1, len(ach)); pit = min(200, 1180 / n); x0 = 640 - pit * (n - 1) / 2; accs = [TANG, BUTTER, SAGE, BLUSH]
    for i, (nm, tier) in enumerate(ach):
        x, y, col = x0 + i * pit, 138, accs[i % 4]; k, d = GLYPH.get(nm, GLYPH['_'])
        hexp = ' '.join(f'{x + 54 * math.cos(math.radians(-90 + 60 * j)):.1f},{y + 54 * math.sin(math.radians(-90 + 60 * j)):.1f}' for j in range(6))
        g = (f'<path transform="translate({x:.1f} {y}) scale(1.9)" d="{d}" fill="{col}"/>' if k == 'f' else
             f'<path transform="translate({x:.1f} {y}) scale(1.9)" d="{d}" fill="none" stroke="{col}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>')
        chip = (f'<circle cx="{x + 40:.1f}" cy="{y - 40}" r="16" fill="{col}" stroke="{BG}" stroke-width="3"/>{c.T(x + 40, y - 34.5, f"x{tier}", "b8", 15, BG, "middle")}' if tier > 1 else '')
        c.add(f'<g class="hb" style="--d:{i * .35:.2f}s"><polygon points="{hexp}" fill="url(#hx)" stroke="{col}" stroke-width="2.5" stroke-linejoin="round"/>'
              f'<polygon points="{" ".join(f"{x + 45 * math.cos(math.radians(-90 + 60 * j)):.1f},{y + 45 * math.sin(math.radians(-90 + 60 * j)):.1f}" for j in range(6))}" fill="none" stroke="{col}" stroke-opacity=".25"/>{g}{chip}</g>')
        c.add(c.T(x, 232, nm if c.tw(nm, 'b5', 16) < pit - 10 else nm.split()[0] + ' …', 'b5', 16, TEXT, 'middle'))
    return c


# ───────────────────────── 10 · Competitive ─────────────────────────
def c_cp(D):
    c = Card('cp', 1280, 250, frame=False, label='Competitive programming profiles'); gap = 20; w = (1280 - gap * 3) / 4
    cols = [TANG, BLUSH, SAGE, BUTTER]
    c.css += ['.fz{animation:fz 4s ease-in-out var(--d) infinite alternate}', kf('fz', [('from', 'transform:translateY(0)'), ('to', 'transform:translateY(-6px)')]),
              '.sh{animation:sh 5s ease-in-out var(--d) infinite}', kf('sh', [('0%,55%', 'transform:translateX(-120px) skewX(-20deg)'), ('85%,100%', f'transform:translateX({w + 140:.0f}px) skewX(-20deg)')]),
              '.pf{transform-box:fill-box;transform-origin:left;animation:pf 1.8s ease-out var(--d) both}', kf('pf', [('from', 'transform:scaleX(0)')])]
    c.defs.append('<linearGradient id="shg" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".4"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    for i, (nm, slug, head, sub, p) in enumerate(P['platforms']):
        x = i * (w + gap); col = cols[i]; d = f'--d:{i * .4:.1f}s'
        c.defs.append(f'<clipPath id="cc{i}"><rect x="{x}" y="14" width="{w}" height="222" rx="22"/></clipPath>')
        c.add(f'<g class="fz" style="{d}"><rect x="{x}" y="14" width="{w}" height="222" rx="22" fill="{col}"/>'
              f'<g opacity=".16">{c.logo(slug, x + w - 70, 140, 170, BG)}</g>'
              f'{c.T(x + 24, 62, nm, "b8", 28, BG)}{c.T(x + 24, 112, head, "b8", 30, BG)}{c.T(x + 24, 140, sub, "m", 14, mix(BG, col, .25))}'
              f'<rect x="{x + 24}" y="190" width="{w - 48:.0f}" height="8" rx="4" fill="{BG}" opacity=".18"/><rect class="pf" style="{d}" x="{x + 24}" y="190" width="{(w - 48) * p:.0f}" height="8" rx="4" fill="{BG}"/>'
              f'<g clip-path="url(#cc{i})"><rect class="sh" style="{d}" x="{x}" y="14" width="90" height="222" fill="url(#shg)"/></g></g>')
    return c


# ───────────────────────── 11 · Projects ─────────────────────────
def c_proj(D, i):
    ttl, repo, desc, lang, tech = P['projects'][i]; col = [TANG, BLUSH, SAGE, BUTTER][i]
    c = Card(f'proj{i}', 630, 236, frame=False, label=f'{ttl} repository card')
    c.css += ['.fz{animation:fz 4.5s ease-in-out var(--d) infinite alternate}', kf('fz', [('from', 'transform:translateY(0)'), ('to', 'transform:translateY(-4px)')]),
              '.sh{animation:sh 6s ease-in-out infinite}', kf('sh', [('0%,60%', 'transform:translateX(-140px) skewX(-20deg)'), ('90%,100%', 'transform:translateX(760px) skewX(-20deg)')])]
    c.defs += ['<linearGradient id="shg" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".4"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>',
               '<clipPath id="pc"><rect x="3" y="6" width="624" height="224" rx="20"/></clipPath>']
    t = c.T(64, 62, repo, 'b8', 26, BG); chip = c.tw('Public', 'm', 12) + 24
    L = c.wrap(desc, 'b5', 18, 560, 2)
    out = f'<g><rect x="3" y="6" width="624" height="224" rx="20" fill="{col}"/>'
    out += f'<g transform="translate(36 52)"><path d="M-9 -10 h14 a3 3 0 0 1 3 3 v14 a3 3 0 0 1 -3 3 h-14 a3 3 0 0 1 -3 -3 v-14 a3 3 0 0 1 3 -3z M-3 -10 v20" fill="none" stroke="{BG}" stroke-width="2" stroke-linecap="round"/></g>{t}'
    out += f'<rect x="{606 - chip}" y="40" width="{chip}" height="26" rx="13" fill="none" stroke="{BG}" stroke-opacity=".55"/>{c.T(606 - chip / 2, 58, "Public", "m", 12, BG, "middle")}'
    out += ''.join(c.T(36, 108 + j * 26, ln, 'b5', 18, mix(BG, col, .1)) for j, ln in enumerate(L))
    out += f'<rect x="36" y="172" width="{c.tw(lang, "b7", 14) + 38:.0f}" height="30" rx="15" fill="{BG}"/><circle cx="54" cy="187" r="5" fill="{col}"/>{c.T(66, 192, lang, "b7", 14, TEXT)}'
    tx = 36 + c.tw(lang, 'b7', 14) + 38 + 14
    for j, s in enumerate(tech):
        out += f'<rect x="{tx + j * 40}" y="172" width="32" height="30" rx="10" fill="{BG}" opacity=".12"/>{c.logo(s, tx + j * 40 + 16, 187, 16, BG)}'
    out += f'<g clip-path="url(#pc)"><rect class="sh" x="0" y="6" width="90" height="224" fill="url(#shg)"/></g></g>'
    c.add(out)
    return c


# ───────────────────────── 12 · Buttons + footer ─────────────────────────
def c_btn(D, key):
    nm, slug, url = P['links'][key]; col = '#' + (ICONS.get(slug, {}).get('hex') or TOOLS[slug][1])
    col = mix(col, '#fff', .55) if lum(col) < .25 else col
    c = Card(f'btn-{key}', 200, 72, frame=False, label=nm)
    c.css += ['.gl{transform-box:fill-box;transform-origin:center;animation:gl 2.4s ease-in-out infinite alternate}', kf('gl', [('from', 'opacity:.35;transform:scaleX(.55)'), ('to', 'opacity:1;transform:scaleX(1)')])]
    c.defs += [f'<linearGradient id="ul" x1="0" x2="1"><stop offset="0" stop-color="{col}" stop-opacity="0"/><stop offset=".5" stop-color="{col}"/><stop offset="1" stop-color="{col}" stop-opacity="0"/></linearGradient>']
    w = c.tw(nm, 'b7', 19); tot = 30 + 12 + w; x = 100 - tot / 2
    c.add(f'<rect x="3" y="3" width="194" height="58" rx="16" fill="#15171A" stroke="{BORDER}"/>{c.logo(slug, x + 15, 32, 28, col)}{c.T(x + 42, 39, nm, "b7", 19, TEXT)}'
          f'<rect class="gl" x="30" y="54" width="140" height="9" rx="4.5" fill="url(#ul)" opacity=".3"/><rect class="gl" x="40" y="58" width="120" height="2.5" rx="1.2" fill="url(#ul)"/>')
    return c


def c_footer(D):
    t = 'Thanks for stopping by — let\u2019s build something that scales.'
    c = Card('footer', 1280, 96, label=t); w = c.tw(t, 'm', 24); n = len(t); x = 640 - w / 2
    c.defs.append(f'<clipPath id="ft"><rect class="fw" x="{x:.1f}" y="30" width="{w + 4:.0f}" height="44"/></clipPath>')
    c.css += [kf('fw', [('0%', 'transform:scaleX(0)'), ('0.01%', f'transform:scaleX(0);animation-timing-function:steps({n},end)'), ('55%', 'transform:scaleX(1)'), ('88%', 'transform:scaleX(1)'), ('94%,100%', 'transform:scaleX(0)')]),
              '.fw{transform-box:fill-box;transform-origin:left center;animation:fw 11s infinite both}',
              kf('fc', [('0%', 'transform:translateX(0)'), ('0.01%', f'transform:translateX(0);animation-timing-function:steps({n},end)'), ('55%', f'transform:translateX({w:.1f}px)'), ('88%', f'transform:translateX({w:.1f}px)'), ('94%,100%', 'transform:translateX(0)')]),
              f'.fc{{animation:fc 11s infinite both;transform:translateX({w:.1f}px)}}', '.blink{animation:blink 1s steps(1) infinite}', kf('blink', [('50%', 'opacity:0')])]
    c.add(f'<g clip-path="url(#ft)">{c.T(x, 62, t, "m", 24, MUTED)}</g><g class="fc"><rect class="blink" x="{x + 2:.1f}" y="40" width="13" height="28" fill="{TANG}"/></g>')
    c.add(c.T(x - 28, 62, '$', 'm', 24, TANG))
    return c


# ───────────────────────── README ─────────────────────────
def readme(files):
    L, u = P['login'], 'profile/cards/'
    im = lambda f, w, alt: f'<img src="{u}{f}" width="{w}" alt="{alt}"/>'
    p = lambda *x: '<p align="center">\n  ' + '\n  '.join(x) + '\n</p>\n'
    s = '<!-- generated by profile/render.py; edit profile/render.py, not the SVGs -->\n'
    s += p(im('01-header.svg', '100%', f'{P["name"]} header'))
    s += f'<p align="center">\n  <img src="https://komarev.com/ghpvc/?username={L}&color=FF8A3D&style=flat-square&label=Profile+Views" alt="Profile views"/>\n</p>\n\n'
    s += p(im('02-about.svg', '66.5%', 'About me'), im('02b-idcard.svg', '32.5%', 'Developer ID card')) + '\n'
    s += p(im('03-stack.svg', '100%', 'Tech stack')) + '\n'
    s += p(im('04a-stats.svg', '49%', 'GitHub stats'), im('04b-langs.svg', '49%', 'Most used languages')) + '\n'
    for f, a in [('05-streak.svg', 'Streak'), ('06-tetris.svg', 'Contribution Tetris'), ('09-achievements.svg', 'Achievements'), ('10-competitive.svg', 'Competitive programming')]: s += p(im(f, '100%', a)) + '\n'
    pr = [f'<a href="https://github.com/{L}/{r}"><img src="{u}11-proj-{i + 1}.svg" width="49%" alt="{t}"/></a>' for i, (t, r, *_) in enumerate(P['projects'])]
    s += p(*pr[:2]) + p(*pr[2:]) + '\n'
    s += p(*[f'<a href="{v[2]}"><img src="{u}12-btn-{k}.svg" width="13.4%" alt="{v[0]}"/></a>' for k, v in P['links'].items()]) + '\n'
    s += p(im('13-footer.svg', '100%', 'Thanks for stopping by'))
    (HERE.parent / 'README.md').write_text(s, encoding='utf8')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for f_ in OUT.glob('*.svg'): f_.unlink()   # drop stale cards (e.g. removed 07/08)
    try: D = fetch_github(P['login']); print('live GitHub data')
    except Exception as e: print('! using SAMPLE data:', e); D = sample_data()
    try: D['ach'] = fetch_achievements(P['login']); D['ach_sample'] = False
    except Exception as e:
        print('! achievements fallback:', e); D['ach_sample'] = True
        D['ach'] = [('Pull Shark', 2), ('Quickdraw', 1), ('YOLO', 1), ('Starstruck', 1), ('Pair Extraordinaire', 1), ('Galaxy Brain', 1)]
    try: load_avatar(D)
    except Exception as e: raise SystemExit(f'avatar failed: {e}')
    derive(D)
    jobs = [('01-header', c_header), ('02-about', c_about), ('02b-idcard', c_id), ('03-stack', c_stack), ('04a-stats', c_stats), ('04b-langs', c_langs), ('05-streak', c_streak),
            ('06-tetris', c_tetris), ('09-achievements', c_ach), ('10-competitive', c_cp),
            *[(f'11-proj-{i + 1}', (lambda D, i=i: c_proj(D, i))) for i in range(4)],
            *[(f'12-btn-{k}', (lambda D, k=k: c_btn(D, k))) for k in P['links']], ('13-footer', c_footer)]
    for name, fn in jobs:
        svg = fn(D).svg(); (OUT / f'{name}.svg').write_text(svg, encoding='utf8'); print(f'  {name}.svg  {len(svg) / 1024:.0f} KB')
    readme(jobs)


if __name__ == '__main__': main()
