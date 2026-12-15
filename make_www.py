import os, re, shutil, json, html
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.environ.get('SITE', '/home/claude/docaura'); OUT = os.path.join(HERE, 'www'); SH = os.path.join(HERE, 'shell')
VERSION = '1.2.2'
home = open(os.path.join(SRC, 'index.html')).read()
grid = home[home.find('id="tool-grid"'):]
grid = grid[:grid.find('</div>', grid.find('</a><h3') if False else 0)] if False else grid
# Walk groups and tool cards
tokens = re.finditer(r'<h3 class="grid-h">(.*?)</h3>|<a class="tool" href="\./([a-z0-9-]+)/"[^>]*data-keys="([^"]*)"[^>]*>(.*?)</a>', grid, re.S)
groups, info, cur = [], {}, None
for m in tokens:
    if m.group(1):
        cur = (html.unescape(m.group(1)), []); groups.append(cur); continue
    slug, keys, inner = m.group(2), m.group(3), m.group(4)
    if not os.path.isdir(os.path.join(SRC, slug)) or slug in info: continue
    icon = re.search(r'<svg.*?</svg>', inner, re.S).group(0)
    name = html.unescape(re.sub('<.*?>', '', re.search(r'<span class="t">(.*?)</span>', inner, re.S).group(1)))
    desc = html.unescape(re.sub('<.*?>', '', (re.search(r'<span class="d">(.*?)</span>', inner, re.S) or [None, ''])[1] if re.search(r'<span class="d">', inner) else ''))
    info[slug] = {'name': name, 'icon': icon, 'desc': desc, 'keys': html.unescape(keys)}
    cur[1].append(slug)
    if len(info) > 200: break
IMG_ICON = '<svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="#3B2D8F" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="12" cy="10" r="3"/><path d="M6 19c1.5-3 4-4 6-4s4.5 1 6 4"/></svg>'
EXTRA = {'white-background-photo': ('White background photo', 'Make the background of any photo plain white.'),
         'photo-with-name-and-date': ('Photo with name & date', 'Add your name and date below a form photo.')}
for slug, (n, d) in EXTRA.items():
    if os.path.isdir(os.path.join(SRC, slug)) and slug not in info:
        info[slug] = {'name': n, 'icon': IMG_ICON, 'desc': d, 'keys': n.lower()}
        groups[[g[0] for g in groups].index(next(g[0] for g in groups if 'resize-image' in g[1]))][1].append(slug)
pages = sorted(info) + ['privacy', 'terms', 'about', 'contact']
print(len(info), 'tools in', len(groups), 'groups')

if os.path.exists(OUT): shutil.rmtree(OUT)
os.makedirs(OUT)
def ign(d, names):
    skip = {'og', 'screens', '.DS_Store'}
    return [n for n in names if n in skip]
shutil.copytree(os.path.join(SRC, 'assets'), os.path.join(OUT, 'assets'), ignore=ign)
os.makedirs(os.path.join(OUT, 'app'))
# Android packaging unpacks .gz assets and drops the extension, so ship them unpacked and tell the OCR tool
import gzip, glob
for gz in glob.glob(os.path.join(OUT, '**', '*.gz'), recursive=True):
    open(gz[:-3], 'wb').write(gzip.open(gz).read()); os.remove(gz)
ocr = os.path.join(OUT, 'assets/js/tools/image-to-text.js')
t = open(ocr).read(); assert 'gzip: true' in t
open(ocr, 'w').write(t.replace('gzip: true', 'gzip: false'))
for f in ('bridge.js', 'native.css', 'home.js', 'home.css'): shutil.copy(os.path.join(SH, f), os.path.join(OUT, 'app', f))

for p in pages:
    sp = os.path.join(SRC, p, 'index.html')
    if not os.path.exists(sp): continue
    s = open(sp).read()
    s = re.sub(r'<script[^>]*(googlesyndication|umami|googletagmanager|clarity)[^>]*>\s*</script>', '', s)
    s = re.sub(r'<script type="speculationrules">.*?</script>', '', s, flags=re.S)
    s = re.sub(r'<link rel="manifest"[^>]*>', '', s)
    s = re.sub(r'<meta http-equiv="Content-Security-Policy"[^>]*>', '', s)
    s = s.replace('<script src="../assets/js/site-config.js', '<script src="../app/flag.js"></script><link rel="stylesheet" href="../app/native.css"><script src="../assets/js/site-config.js', 1)
    s = re.sub(r'href="((?:\.\./|\./)(?:[a-z0-9-]+/)*)"', lambda m: 'href="%sindex.html"' % m.group(1), s)
    s = s.replace('</body>', '<script src="../app/bridge.js" defer></script></body>', 1)
    os.makedirs(os.path.join(OUT, p), exist_ok=True)
    open(os.path.join(OUT, p, 'index.html'), 'w').write(s)

POPULAR = ['resize-image', 'compress-pdf', 'jpg-to-pdf', 'passport-photo', 'signature-resize', 'merge-pdf', 'resume-builder', 'photo-signature-joiner']
def q(slug):
    i = info[slug]; return '<a class="q" href="%s/index.html" data-s="%s"><span class="ic">%s</span><span>%s</span></a>' % (slug, slug, i['icon'], html.escape(i['name']))
tools_html = ''
for g, slugs in groups:
    if not slugs: continue
    rows = ''.join('<a class="row" href="%s/index.html" data-k="%s"><span class="ic">%s</span><span><b>%s</b><small>%s</small></span></a>' % (
        s, html.escape((info[s]['name'] + ' ' + info[s]['keys']).lower()), info[s]['icon'], html.escape(info[s]['name']), html.escape(info[s]['desc'])) for s in slugs)
    tools_html += '<div class="grp"><h2>%s</h2>%s</div>' % (html.escape(g), rows)
sh = open(os.path.join(SH, 'index.html')).read()
sh = (sh.replace('{{PAGES}}', json.dumps(pages)).replace('{{QUICK}}', ''.join(q(s) for s in POPULAR if s in info))
        .replace('{{TOOLS}}', tools_html).replace('{{VERSION}}', VERSION)
        .replace('{{INFO}}', json.dumps({k: {'name': v['name'], 'icon': v['icon']} for k, v in info.items()})))
import base64
css = open(os.path.join(SH, 'home.css')).read()
js = open(os.path.join(SH, 'home.js')).read()
logo = 'data:image/png;base64,' + base64.b64encode(open(os.path.join(SRC, 'assets/img/icon-192.png'), 'rb').read()).decode()
sh = sh.replace('<link rel="stylesheet" href="app/home.css">', '<style>' + css + '</style>')
sh = sh.replace('<script src="app/home.js"></script>', '<script>' + js + '</script>')
sh = sh.replace('src="assets/img/icon-192.png"', 'src="' + logo + '"')
# Safe sizes even if styles fail
sh = re.sub(r'<svg viewBox="0 0 24 24">', '<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">', sh)
open(os.path.join(OUT, 'index.html'), 'w').write(sh)
open(os.path.join(OUT, 'app', 'flag.js'), 'w').write('window.DOCAURA_NATIVE=1;window.APP_PAGES=%s;\n' % json.dumps(pages))
missing = [s for s in POPULAR if s not in info]
print('missing popular:', missing)
