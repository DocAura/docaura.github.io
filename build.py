"""Builds the static website into public/ from content/<lang>/*.json.
Standard library only, so Cloudflare Pages can run it with: python build.py

    python build.py          # real site from content/
    python build.py --demo   # preview the design with sample articles from samples/
"""
import datetime
import glob
import html
import json
import math
import os
import shutil
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(ROOT, "config.json"), encoding="utf-8") as f:
    CFG = json.load(f)
DEMO = "--demo" in sys.argv
OUT = os.path.join(ROOT, "preview" if DEMO else "public")
SRC = os.path.join(ROOT, "samples" if DEMO else "content")
BASE = CFG["base_url"].rstrip("/")
LANGS = CFG["languages"]
E = html.escape

# Headline font + body font per language. Anek is one family designed across
# Indian scripts (consistent bold headlines); Noto Sans is the most readable body
# face for each script. Latin uses Fraunces (characterful serif) + Source Serif 4.
FONTS = {
    "en": ("Bricolage+Grotesque:opsz,wght@12..96,700;12..96,800", "Newsreader:opsz,wght@6..72,400;6..72,600",
           "'Bricolage Grotesque', 'Inter', system-ui, sans-serif", "'Newsreader', Georgia, serif"),
    "te": ("Anek+Telugu:wght@600;800", "Noto+Sans+Telugu:wght@400;600",
           "'Anek Telugu', sans-serif", "'Noto Sans Telugu', sans-serif"),
    "hi": ("Anek+Devanagari:wght@600;800", "Noto+Sans+Devanagari:wght@400;600",
           "'Anek Devanagari', sans-serif", "'Noto Sans Devanagari', sans-serif"),
    "ta": ("Anek+Tamil:wght@600;800", "Noto+Sans+Tamil:wght@400;600",
           "'Anek Tamil', sans-serif", "'Noto Sans Tamil', sans-serif"),
    "bn": ("Anek+Bangla:wght@600;800", "Noto+Sans+Bengali:wght@400;600",
           "'Anek Bangla', sans-serif", "'Noto Sans Bengali', sans-serif"),
}
UI_FONT = "Inter:wght@500;700;800"

LABELS = {
    "en": {"tldr": "In 30 seconds", "next": "Read next", "more": "More stories", "trending": "Trending",
           "wa": "Share on WhatsApp", "copy": "Copy link", "sources": "Sources", "also": "Also in"},
    "te": {"tldr": "30 సెకన్లలో", "next": "ఇది కూడా చదవండి", "more": "మరిన్ని వార్తలు", "trending": "ట్రెండింగ్",
           "wa": "వాట్సాప్‌లో షేర్ చేయండి", "copy": "లింక్ కాపీ", "sources": "మూలాలు", "also": "ఇతర భాషల్లో"},
    "hi": {"tldr": "30 सेकंड में", "next": "यह भी पढ़ें", "more": "और खबरें", "trending": "ट्रेंडिंग",
           "wa": "व्हाट्सऐप पर शेयर करें", "copy": "लिंक कॉपी करें", "sources": "स्रोत", "also": "अन्य भाषाओं में"},
    "ta": {"tldr": "30 விநாடிகளில்", "next": "இதையும் படியுங்கள்", "more": "மேலும் செய்திகள்", "trending": "டிரெண்டிங்",
           "wa": "வாட்ஸ்அப்பில் பகிர்", "copy": "இணைப்பை நகலெடு", "sources": "ஆதாரங்கள்", "also": "பிற மொழிகளில்"},
    "bn": {"tldr": "৩০ সেকেন্ডে", "next": "আরও পড়ুন", "more": "আরও খবর", "trending": "ট্রেন্ডিং",
           "wa": "হোয়াটসঅ্যাপে শেয়ার করুন", "copy": "লিংক কপি করুন", "sources": "সূত্র", "also": "অন্য ভাষায়"},
}


CATEGORIES = {
    "world": {"en": "World", "te": "ప్రపంచం", "hi": "दुनिया", "ta": "உலகம்", "bn": "বিশ্ব"},
    "india": {"en": "India", "te": "భారత్", "hi": "भारत", "ta": "இந்தியா", "bn": "ভারত"},
    "sports": {"en": "Sports", "te": "క్రీడలు", "hi": "खेल", "ta": "விளையாட்டு", "bn": "খেলা"},
    "entertainment": {"en": "Entertainment", "te": "వినోదం", "hi": "मनोरंजन", "ta": "பொழுதுபோக்கு", "bn": "বিনোদন"},
    "tech": {"en": "Tech", "te": "టెక్", "hi": "टेक", "ta": "தொழில்நுட்பம்", "bn": "প্রযুক্তি"},
    "lifestyle": {"en": "Lifestyle", "te": "లైఫ్‌స్టైల్", "hi": "लाइफस्टाइल", "ta": "வாழ்க்கை முறை", "bn": "লাইফস্টাইল"},
    "fashion": {"en": "Fashion", "te": "ఫ్యాషన్", "hi": "फैशन", "ta": "ஃபேஷன்", "bn": "ফ্যাশন"},
    "science": {"en": "Science & Weather", "te": "సైన్స్ & వాతావరణం", "hi": "विज्ञान और मौसम", "ta": "அறிவியல் & வானிலை", "bn": "বিজ্ঞান ও আবহাওয়া"},
}
EXTRA = {
    "en": {"home": "Home", "blast": "Today's Blasting News", "week": "Trending this week", "soon": "Stories in this section are coming soon.", "all": "See all"},
    "te": {"home": "హోమ్", "blast": "ఈరోజు బ్లాస్టింగ్ న్యూస్", "week": "ఈ వారం ట్రెండింగ్", "soon": "ఈ విభాగంలో వార్తలు త్వరలో వస్తాయి.", "all": "అన్నీ చూడండి"},
    "hi": {"home": "होम", "blast": "आज की धमाकेदार खबरें", "week": "इस हफ्ते ट्रेंडिंग", "soon": "इस सेक्शन में खबरें जल्द आएंगी।", "all": "सभी देखें"},
    "ta": {"home": "முகப்பு", "blast": "இன்றைய பரபரப்பு செய்திகள்", "week": "இந்த வாரம் டிரெண்டிங்", "soon": "இந்தப் பிரிவில் செய்திகள் விரைவில் வரும்.", "all": "அனைத்தும்"},
    "bn": {"home": "হোম", "blast": "আজকের ধামাকা খবর", "week": "এই সপ্তাহে ট্রেন্ডিং", "soon": "এই বিভাগে খবর শিগগিরই আসছে।", "all": "সব দেখুন"},
}
for _l, _t in {"en": "Illustration: Trendy News", "te": "చిత్రం: ట్రెండీ న్యూస్", "hi": "चित्रण: ट्रेंडी न्यूज़",
               "ta": "விளக்கப்படம்: ட்ரெண்டி நியூஸ்", "bn": "অলংকরণ: ট্রেন্ডি নিউজ"}.items():
    EXTRA[_l]["illus"] = _t
for _l, _d in EXTRA.items():
    LABELS[_l].update(_d)


def cat_name(cat, lang):
    return CATEGORIES.get(cat, CATEGORIES["world"]).get(lang) or CATEGORIES.get(cat, CATEGORIES["world"])["en"]


def menu(lang, active=""):
    items = [(f"/{lang}/", L(lang, "home"), active == "home")] + [
        (f"/{lang}/c/{c}.html", cat_name(c, lang), active == c) for c in CATEGORIES]
    links = "".join(f'<a href="{u}" class="{"on" if on else ""}">{E(t)}</a>' for u, t, on in items)
    return f'<nav class="menu"><div class="wrap">{links}</div></nav>'


def L(lang, key):
    return LABELS.get(lang, LABELS["en"])[key]

CSS = """
:root{--paper:#faf7f2;--ink:#141414;--soft:#5b5853;--line:#e7e1d8;--card:#fff;--accent:#e63b2e;--accent-ink:#fff;
--tint:#fff1ec;--ui:'Inter',system-ui,sans-serif;--head:'Bricolage Grotesque','Inter',system-ui,sans-serif;--body:'Newsreader',Georgia,serif}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--paper:#111110;--ink:#f1eee9;--soft:#a39f98;--line:#2a2927;--card:#191917;--tint:#2a1714;color-scheme:dark}}
:root[data-theme=dark]{--paper:#111110;--ink:#f1eee9;--soft:#a39f98;--line:#2a2927;--card:#191917;--tint:#2a1714;color-scheme:dark}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--paper);color:var(--ink);font-family:var(--body);font-size:19px;line-height:1.7}
a{color:inherit;text-decoration:none}
.wrap{max-width:1080px;margin:0 auto;padding:0 16px}.narrow{max-width:680px;margin:0 auto;padding:0 16px}
/* masthead */
.mast{background:#141414;color:#faf7f2;position:sticky;top:0;z-index:10;box-shadow:0 2px 0 var(--accent)}
.mast .wrap{display:flex;align-items:center;justify-content:space-between;gap:12px;padding-top:12px;padding-bottom:12px}
.logo{font-family:var(--ui);font-weight:800;font-size:1.35rem;letter-spacing:-.03em;white-space:nowrap}
.logo b{color:var(--accent)}.logo i{font-style:normal;display:inline-block;width:.5em;height:.5em;border-radius:50%;
background:var(--accent);margin-left:4px;vertical-align:.2em;animation:pulse 1.6s infinite}
@keyframes pulse{50%{opacity:.25}}
.langs{display:flex;gap:4px;overflow-x:auto;scrollbar-width:none;font-family:var(--ui);font-size:.85rem}
.langs a{padding:4px 10px;border-radius:99px;white-space:nowrap;color:#b9b4ac}.langs a:hover{color:#fff}
.langs a.on{background:var(--accent);color:#fff}
.ticker{font-family:var(--ui);font-size:.8rem;border-bottom:1px solid var(--line);overflow:hidden;white-space:nowrap}
.ticker .wrap{display:flex;gap:18px;padding-top:8px;padding-bottom:8px}
.ticker strong{color:var(--accent);text-transform:uppercase;letter-spacing:.08em}
.ticker a{color:var(--soft)}.ticker a:hover{color:var(--ink)}
.menu{background:var(--card);border-bottom:1px solid var(--line);font-family:var(--ui);font-size:.88rem;font-weight:700}
.menu .wrap{display:flex;gap:2px;overflow-x:auto;scrollbar-width:none;white-space:nowrap}
.menu a{padding:11px 12px;color:var(--soft);border-bottom:3px solid transparent}.menu a:hover{color:var(--ink)}
.menu a.on{color:var(--ink);border-bottom-color:var(--accent)}
html:not([lang=en]) .menu{font-family:var(--head);font-weight:600}
.blast{display:inline-flex;align-items:center;gap:8px;font-family:var(--ui);font-weight:800;font-size:.8rem;letter-spacing:.1em;
text-transform:uppercase;color:#fff;background:#141414;padding:6px 12px;border-radius:99px;margin-top:26px}
.blast:before{content:"";width:8px;height:8px;border-radius:50%;background:var(--accent);animation:pulse 1.6s infinite}
html:not([lang=en]) .ticker{font-family:var(--body)}html:not([lang=en]) .ticker strong{letter-spacing:0;text-transform:none}
html:not([lang=en]) .blast{letter-spacing:0;text-transform:none;font-family:var(--head)}
.week{display:grid;gap:0;padding:8px 0 10px;counter-reset:w}@media(min-width:760px){.week{grid-template-columns:1fr 1fr;column-gap:32px}}
.week a{display:grid;grid-template-columns:auto 1fr;gap:14px;align-items:baseline;padding:12px 0;border-bottom:1px solid var(--line)}
.week a:before{counter-increment:w;content:counter(w,decimal-leading-zero);font-family:var(--ui);font-weight:800;color:var(--accent);font-size:1.1rem}
.week h3{font-size:1.05rem;line-height:1.3}.week a:hover h3{color:var(--accent)}
.sec-title a{font-size:.75rem;color:var(--accent);letter-spacing:.05em;order:3}
.thumb{display:block;width:100%;aspect-ratio:16/9;object-fit:cover;border-radius:10px;margin-bottom:6px;background:var(--line)}
.hero{display:block;width:100%;height:auto;aspect-ratio:16/9;object-fit:cover;border-radius:14px;background:var(--line);margin-bottom:14px}
.fig{margin:22px 0 0}.fig .hero{margin:0}.fig figcaption{font-family:var(--ui);font-size:.75rem;color:var(--soft);margin-top:6px}
/* type */
.kicker{font-family:var(--ui);font-weight:700;font-size:.72rem;letter-spacing:.12em;text-transform:uppercase;color:var(--accent)}
.meta{font-family:var(--ui);font-size:.8rem;color:var(--soft)}
h1,h2,h3{font-family:var(--head);font-weight:800;letter-spacing:-.025em;margin:0}
/* home */
.lead{display:grid;gap:28px;padding:36px 0 32px;border-bottom:1px solid var(--line)}
@media(min-width:860px){.lead{grid-template-columns:1.6fr 1fr}}
.lead-main{position:relative}.lead-main h2{font-size:clamp(2.1rem,5.8vw,3.6rem);line-height:1.04;margin:12px 0 16px}
.lead-main .kicker{background:var(--accent);color:#fff;padding:4px 10px;border-radius:4px;display:inline-block}
.lead-main .kicker .rank{color:#fff}
.lead-main p{font-size:1.15rem;color:var(--soft);margin:0 0 14px;max-width:38ch}
.lead-main a:hover h2{text-decoration:underline;text-decoration-color:var(--accent);text-decoration-thickness:3px;text-underline-offset:6px}
.side{display:grid;gap:0;align-content:start}
.side a{display:grid;grid-template-columns:auto 1fr;gap:14px;padding:14px 0;border-top:1px solid var(--line)}
.side a:first-child{border-top:0;padding-top:0}
.rank{font-family:var(--ui);font-weight:800;font-size:2rem;line-height:1;color:var(--accent);min-width:1.3em}
.side h3{font-size:1.12rem;line-height:1.25}.side a:hover h3{color:var(--accent)}
.sec-title{font-family:var(--ui);font-weight:800;font-size:.8rem;letter-spacing:.14em;text-transform:uppercase;
margin:34px 0 4px;display:flex;align-items:center;gap:10px}.sec-title:after{content:"";flex:1;height:1px;background:var(--line)}
.grid{display:grid;gap:18px;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));padding:16px 0 20px}
.card{display:flex;flex-direction:column;gap:8px;background:var(--card);border:1px solid var(--line);border-radius:14px;
padding:20px;transition:transform .15s,box-shadow .15s;border-top:5px solid var(--c,var(--accent))}.card .kicker{color:var(--c,var(--accent))}
.card:hover{transform:translateY(-3px);box-shadow:0 12px 30px rgba(0,0,0,.10)}
.card h3{font-size:1.3rem;line-height:1.22}.card p{margin:0;color:var(--soft);font-size:1rem;line-height:1.55;flex:1}
/* article */
.progress{position:fixed;top:0;left:0;height:3px;background:var(--accent);width:0;z-index:20}
article header{padding:36px 0 8px}
article h1{font-size:clamp(2rem,6vw,3rem);line-height:1.08;margin:10px 0 14px}
.dek{font-size:1.2rem;color:var(--soft);margin:0 0 14px;line-height:1.5}
.tldr{background:var(--tint);border-left:4px solid var(--accent);border-radius:0 12px 12px 0;padding:16px 20px;margin:24px 0}
.tldr strong{font-family:var(--ui);font-size:.75rem;letter-spacing:.12em;text-transform:uppercase;color:var(--accent)}
.tldr ul{margin:8px 0 0;padding-left:20px}.tldr li{margin:4px 0;font-size:1.05rem;line-height:1.5}
.body h2{font-size:1.5rem;line-height:1.25;margin:38px 0 8px}
.body p{margin:0 0 18px}
html[lang=en] .body>section:first-child p:first-of-type::first-letter{font-family:var(--head);font-weight:900;float:left;
font-size:3.4em;line-height:.9;padding:6px 10px 0 0;color:var(--accent)}
/* Indic scripts: letter-spacing and uppercase break letter shaping, and they need more line height */
html:not([lang=en]) h1,html:not([lang=en]) h2,html:not([lang=en]) h3,html:not([lang=en]) .kicker{letter-spacing:0;text-transform:none}
html:not([lang=en]) h1,html:not([lang=en]) h2,html:not([lang=en]) h3{line-height:1.35;font-weight:800}
html:not([lang=en]) body{font-size:18px;line-height:1.85}html:not([lang=en]) .kicker{font-family:var(--head);font-size:.85rem}
.share{display:flex;flex-wrap:wrap;gap:10px;margin:28px 0;font-family:var(--ui);font-size:.9rem}
.share a,.share button{border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:99px;
padding:9px 16px;cursor:pointer;font:inherit;font-weight:700}
.share .wa{background:#25d366;border-color:#25d366;color:#fff}
.tags{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0}.tags span{font-family:var(--ui);font-size:.75rem;
border:1px solid var(--line);border-radius:99px;padding:2px 10px;color:var(--soft)}
.sources{font-family:var(--ui);font-size:.85rem;color:var(--soft);border-top:1px solid var(--line);margin-top:30px;padding-top:14px}
.sources ul{padding-left:18px}.sources a{text-decoration:underline}
.next{border-top:3px solid var(--ink);margin-top:40px}
.page{padding:36px 0}.page h1{font-size:2.2rem;margin-bottom:12px}.page a{color:var(--accent);text-decoration:underline}
footer{border-top:1px solid var(--line);margin-top:56px;padding:24px 0 40px;font-family:var(--ui);font-size:.85rem;color:var(--soft)}
footer a{margin-right:14px}footer a:hover{color:var(--ink)}
"""

JS = """
document.querySelectorAll('time[datetime]').forEach(function(t){
 var d=(Date.now()-new Date(t.getAttribute('datetime')))/36e5, s;
 var W={en:[' min ago',' h ago',' d ago'],te:[' ని. క్రితం',' గం. క్రితం',' రోజుల క్రితం'],hi:[' मिनट पहले',' घंटे पहले',' दिन पहले'],
 ta:[' நிமிடம் முன்',' மணி நேரம் முன்',' நாள் முன்'],bn:[' মিনিট আগে',' ঘণ্টা আগে',' দিন আগে']}[document.documentElement.lang]||[' min ago',' h ago',' d ago'];
 if(d<0)return; if(d<1)s=Math.max(1,Math.round(d*60))+W[0]; else if(d<24)s=Math.round(d)+W[1];
 else if(d<168)s=Math.round(d/24)+W[2]; else return; t.textContent=s;});
var bar=document.querySelector('.progress');
if(bar)addEventListener('scroll',function(){var h=document.documentElement;
 bar.style.width=(100*h.scrollTop/(h.scrollHeight-h.clientHeight))+'%';},{passive:true});
var cp=document.querySelector('[data-copy]');
if(cp)cp.addEventListener('click',function(){navigator.clipboard&&navigator.clipboard.writeText(location.href);
 cp.textContent='Link copied ✓';});
"""


def load_articles():
    arts = []
    for path in glob.glob(os.path.join(SRC, "*", "*.json")):
        with open(path, encoding="utf-8") as f:
            a = json.load(f)
        if a.get("lang") in LANGS:
            arts.append(a)
    arts.sort(key=lambda a: a["date"], reverse=True)
    return arts


def minutes(a):
    words = sum(len(p.split()) for s in a["sections"] for p in s.get("paragraphs", []))
    return max(1, math.ceil(words / 200))


def nice_date(iso):
    return datetime.datetime.fromisoformat(iso).strftime("%d %b %Y")


def stamp(a):
    return (f'<time datetime="{E(a["date"])}">{nice_date(a["date"])}</time> · '
            f'{minutes(a)} min read')


def page(title, desc, path, body, lang="en", alternates=None, extra_head="", ticker="", active=""):
    url = f"{BASE}/{path}"
    head_f, body_f, head_css, body_css = FONTS.get(lang, FONTS["en"])
    fonts = f"https://fonts.googleapis.com/css2?family={UI_FONT}&family={head_f}&family={body_f}&display=swap"
    alt = "".join(f'<link rel="alternate" hreflang="{l}" href="{BASE}/{p}">' for l, p in (alternates or {}).items())
    ads = ""
    if CFG.get("adsense_client"):
        ads = (f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js'
               f'?client={E(CFG["adsense_client"])}" crossorigin="anonymous"></script>')
    if CFG.get("goatcounter_code"):
        ads += (f'<script data-goatcounter="https://{E(CFG["goatcounter_code"])}.goatcounter.com/count" '
                'async src="https://gc.zgo.at/count.js"></script>')
    if CFG.get("ga4_id"):
        g = E(CFG["ga4_id"])
        ads += (f'<script async src="https://www.googletagmanager.com/gtag/js?id={g}"></script>'
                "<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments)}"
                f"gtag('js',new Date());gtag('config','{g}');</script>")
    current = path.split("/")[0] if "/" in path else ("en" if path == "" else "")
    langnav = "".join(
        f'<a href="/{c}/" class="{"on" if c == current else ""}" lang="{c}">{E(l["native"])}</a>' for c, l in LANGS.items())
    return f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title><meta name="description" content="{E(desc)}">
<link rel="canonical" href="{url}">{alt}
<meta property="og:type" content="article"><meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{url}">
<meta property="og:site_name" content="{E(CFG['site_name'])}"><meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#e63b2e"><meta name="robots" content="max-image-preview:large">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{fonts}"><link rel="stylesheet" href="/style.css">
<style>:root{{--head:{head_css};--body:{body_css}}}</style>{ads}{extra_head}</head><body>
<header class="mast"><div class="wrap"><a class="logo" href="/">Trendy<b>News</b><i></i></a><nav class="langs">{langnav}</nav></div></header>{menu(lang, active)}
{ticker}<main>{body}</main>
<footer><div class="wrap">© {datetime.date.today().year} {E(CFG['site_name'])} · {E(CFG['tagline'])}<br><br>
<a href="/about.html">About</a><a href="/privacy.html">Privacy</a><a href="/contact.html">Contact</a></div></footer>
<script>{JS}</script></body></html>"""


def write(path, text):
    full = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(text)


def href(a):
    return f'/{a["lang"]}/{a["slug"]}.html'


PALETTE = ["#e63b2e", "#1f6feb", "#0f9d58", "#8e44ad", "#f08c00", "#0b8a8a"]


def color(a):
    key = (a.get("tags") or [a["slug"]])[0]
    return PALETTE[sum(map(ord, key)) % len(PALETTE)]


def img(a):
    return f'/img/{a["slug"]}.jpg' if os.path.exists(os.path.join(SRC, "img", a["slug"] + ".jpg")) else ""


SHOW_IMAGES = False  # pictures are used only as share previews (og:image), not shown on pages


def thumb(a, cls="thumb", lazy=True):
    u = img(a) if SHOW_IMAGES else ""
    if not u:
        return ""
    return (f'<img class="{cls}" src="{u}" alt="{E(a["title"])}" width="1200" height="675"'
            + (' loading="lazy"' if lazy else "") + ">")


def card(a):
    return (f'<a class="card" style="--c:{color(a)}" href="{href(a)}">{thumb(a)}<span class="kicker">{E(a.get("kicker") or (a["tags"] or [""])[0])}</span>'
            f'<h3>{E(a["title"])}</h3><p>{E(a["description"])}</p><span class="meta">{stamp(a)}</span></a>')


def ticker(items, lang="en"):
    if not items:
        return ""
    links = "".join(f'<a href="{href(a)}">{E(a["topic"])}</a>' for a in items[:8])
    return f'<div class="ticker"><div class="wrap"><strong>{L(lang,"trending")}</strong>{links}</div></div>'


def front(items, lang, all_items=None):
    if not items:
        return f'<div class="wrap"><p style="padding:40px 0">{E(L(lang, "soon"))}</p></div>'
    now = datetime.datetime.now(datetime.timezone.utc)
    lead, side = items[0], items[1:5]
    side_html = "".join(
        f'<a href="{href(a)}"><span class="rank">{i}</span><div><span class="kicker">{E(a.get("kicker", ""))}</span>'
        f'<h3>{E(a["title"])}</h3></div></a>' for i, a in enumerate(side, start=2))
    out = (f'<div class="wrap"><span class="blast">{E(L(lang, "blast"))}</span><section class="lead"><div class="lead-main"><a href="{href(lead)}">{thumb(lead, "hero", False)}'
           f'<span class="kicker"><span class="rank" style="font-size:1em">#1</span> &nbsp;{E(lead.get("kicker", ""))}</span>'
           f'<h2>{E(lead["title"])}</h2><p>{E(lead["description"])}</p><span class="meta">{stamp(lead)}</span></a></div>'
           f'<div class="side">{side_html}</div></section>')
    week = [a for a in items if (now - datetime.datetime.fromisoformat(a["date"])).days < 7][:10]
    if len(week) > 1:
        out += (f'<div class="sec-title">{E(L(lang, "week"))}</div><div class="week">'
                + "".join(f'<a href="{href(a)}"><h3>{E(a["title"])}</h3></a>' for a in week) + "</div>")
    for c in CATEGORIES:
        ca = [a for a in items if a.get("category") == c][:3]
        if ca:
            out += (f'<div class="sec-title">{E(cat_name(c, lang))}<a href="/{lang}/c/{c}.html">{E(L(lang, "all"))} →</a></div>'
                    f'<div class="grid">{"".join(card(a) for a in ca)}</div>')
    return out + "</div>"


def category_page(items, lang, c):
    head = f'<div class="wrap"><h1 style="font-size:2.2rem;margin:32px 0 4px">{E(cat_name(c, lang))}</h1>'
    if not items:
        return head + f'<p class="meta" style="padding:20px 0 60px">{E(L(lang, "soon"))}</p></div>'
    return head + f'<div class="grid">{"".join(card(a) for a in items)}</div></div>'


def build():
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    write("style.css", CSS)
    if os.path.isdir(os.path.join(SRC, "img")):
        shutil.copytree(os.path.join(SRC, "img"), os.path.join(OUT, "img"))
    arts = load_articles()
    by_slug = {}
    for a in arts:
        by_slug.setdefault(a["slug"], {})[a["lang"]] = f'{a["lang"]}/{a["slug"]}.html'

    urls = []
    for a in arts:
        path = f'{a["lang"]}/{a["slug"]}.html'
        url = f"{BASE}/{path}"
        urls.append((path, a["date"]))
        same_lang = [x for x in arts if x["lang"] == a["lang"] and x["slug"] != a["slug"]]
        sections = "".join(
            "<section>" + (f'<h2>{E(s["heading"])}</h2>' if s.get("heading") else "")
            + "".join(f"<p>{E(p)}</p>" for p in s.get("paragraphs", [])) + "</section>"
            for s in a["sections"])
        tldr = ""
        if a.get("tldr"):
            tldr = (f'<aside class="tldr"><strong>{L(a["lang"],"tldr")}</strong><ul>'
                    + "".join(f"<li>{E(t)}</li>" for t in a["tldr"]) + "</ul></aside>")
        others = " · ".join(f'<a href="/{p}" lang="{l}">{E(LANGS[l]["native"])}</a>'
                            for l, p in by_slug[a["slug"]].items() if l != a["lang"])
        wa = "https://wa.me/?text=" + urllib.parse.quote(f'{a["title"]} {url}')
        tw = "https://twitter.com/intent/tweet?" + urllib.parse.urlencode({"text": a["title"], "url": url})
        sources = "".join(f'<li><a href="{E(s["link"])}" rel="nofollow noopener" target="_blank">{E(s["title"])}</a>'
                          f'{" – " + E(s["source"]) if s.get("source") else ""}</li>' for s in a["sources"])
        ld = json.dumps({
            "@context": "https://schema.org", "@type": "NewsArticle", "headline": a["title"][:110],
            "description": a["description"], "datePublished": a["date"], "dateModified": a["date"],
            "inLanguage": a["lang"], "mainEntityOfPage": url, "image": [BASE + img(a)] if img(a) else [], "keywords": a.get("tags", []),
            "publisher": {"@type": "Organization", "name": CFG["site_name"]},
            "author": {"@type": "Organization", "name": CFG["site_name"]},
        }, ensure_ascii=False)
        body = (f'<div class="progress"></div><article class="narrow"><header>'
                f'<span class="kicker">{E(a.get("kicker", ""))}</span><h1>{E(a["title"])}</h1>'
                f'<p class="dek">{E(a["description"])}</p><div class="meta">{stamp(a)}'
                + (f" · {L(a['lang'],'also')} {others}" if others else "") + f'</div></header>'
                + (f'<figure class="fig">{thumb(a, "hero", False)}<figcaption>{E(L(a["lang"], "illus"))}</figcaption></figure>' if img(a) and SHOW_IMAGES else "")
                + f'{tldr}'
                f'<div class="body">{sections}</div>'
                f'<div class="share"><a class="wa" href="{wa}" target="_blank" rel="noopener">{L(a["lang"],"wa")}</a>'
                f'<a href="{tw}" target="_blank" rel="noopener">Post on X</a><button data-copy>{L(a["lang"],"copy")}</button></div>'
                '<div class="tags">' + "".join(f"<span>{E(t)}</span>" for t in a.get("tags", [])) + "</div>"
                f'<div class="sources"><strong>{L(a["lang"],"sources")}</strong><ul>{sources}</ul>'
                'This article was written with AI help from the reports above and checked by an editor.</div></article>')
        if same_lang:
            body += (f'<div class="wrap"><div class="sec-title next">{L(a["lang"],"next")}</div>'
                     f'<div class="grid">{"".join(card(x) for x in same_lang[:3])}</div></div>')
        write(path, page(a["title"], a["description"], path, body, a["lang"], by_slug[a["slug"]],
                         f'<script type="application/ld+json">{ld}</script>'
                         + (f'<meta property="og:image" content="{BASE}{img(a)}"><meta property="og:image:width" content="1200">'
                            f'<meta property="og:image:height" content="675"><meta name="twitter:image" content="{BASE}{img(a)}">' if img(a) else ""),
                         active=a.get("category", "")))

    for code, lang in LANGS.items():
        items = [a for a in arts if a["lang"] == code][:60]
        write(f"{code}/index.html", page(f'{CFG["site_name"]} – {lang["name"]}', CFG["tagline"], f"{code}/",
                                          front(items, code), code, ticker=ticker(items, code), active="home"))
        urls.append((f"{code}/", items[0]["date"] if items else None))
        for c in CATEGORIES:
            ci = [x for x in arts if x["lang"] == code and x.get("category") == c][:60]
            cpath = f"{code}/c/{c}.html"
            write(cpath, page(f'{cat_name(c, code)} – {CFG["site_name"]}', CFG["tagline"], cpath,
                              category_page(ci, code, c), code, active=c))
            urls.append((cpath, ci[0]["date"] if ci else None))
        rss = "".join(
            f'<item><title>{E(a["title"])}</title><link>{BASE}{href(a)}</link><guid>{BASE}{href(a)}</guid>'
            f'<description>{E(a["description"])}</description><pubDate>'
            f'{datetime.datetime.fromisoformat(a["date"]).strftime("%a, %d %b %Y %H:%M:%S +0000")}</pubDate></item>'
            for a in items[:30])
        write(f"{code}/rss.xml", f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>'
              f'<title>{E(CFG["site_name"])} ({lang["name"]})</title><link>{BASE}/{code}/</link>'
              f'<description>{E(CFG["tagline"])}</description>{rss}</channel></rss>')

    en = [a for a in arts if a["lang"] == "en"][:30] or arts[:30]
    write("index.html", page(f'{CFG["site_name"]} – {CFG["tagline"]}', CFG["tagline"], "",
                             front(en, "en"), "en", ticker=ticker(en), active="home"))
    urls.append(("", en[0]["date"] if en else None))

    mail = E(CFG["contact_email"])
    simple = lambda t, inner: f'<div class="narrow page"><h1>{t}</h1>{inner}</div>'
    write("about.html", page("About", "About " + CFG["site_name"], "about.html", simple(
        f"About {E(CFG['site_name'])}",
        f"<p>{E(CFG['site_name'])} explains the stories trending around the world in English, Telugu, Hindi, Tamil and "
        "Bengali. Articles are written with the help of AI from published news reports, checked by an editor, and "
        "always link to their original sources.</p>")))
    write("privacy.html", page("Privacy Policy", "Privacy policy", "privacy.html", simple(
        "Privacy Policy",
        "<p>We do not ask you to create an account or collect personal information directly. Third-party vendors, "
        "including Google, use cookies to serve ads based on your prior visits to this and other websites. Google's use "
        "of advertising cookies enables it and its partners to serve ads based on your visits. We count visits with privacy-friendly analytics (GoatCounter and, if enabled, Google Analytics) to see which pages are read and roughly which countries visitors come from; no personal profile is built from this. You can opt out of "
        'personalised advertising at <a href="https://www.google.com/settings/ads">Google Ads Settings</a>.</p>'
        f'<p>Questions: <a href="mailto:{mail}">{mail}</a></p>')))
    write("contact.html", page("Contact", "Contact us", "contact.html", simple(
        "Contact", f'<p>Corrections, feedback or takedown requests: <a href="mailto:{mail}">{mail}</a></p>')))

    sm = "".join(f"<url><loc>{BASE}/{p}</loc>" + (f"<lastmod>{d[:10]}</lastmod>" if d else "") + "</url>"
                 for p, d in urls)
    write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>'
          f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>')
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n")
    if CFG.get("adsense_client"):
        write("ads.txt", f'google.com, {CFG["adsense_client"].replace("ca-", "")}, DIRECT, f08c47fec0942fa0\n')
    print(f"Built {len(arts)} articles into {os.path.basename(OUT)}/")


if __name__ == "__main__":
    build()
