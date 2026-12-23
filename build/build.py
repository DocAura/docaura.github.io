#!/usr/bin/env python3
"""Builds the static site from build/pages/*.html.

Each page file starts with a JSON header inside <!--- ... ---> followed by the page body.
Run:  python3 build/build.py
Output goes to the repo root (index.html, compress-pdf/index.html, ...), ready for GitHub Pages.
"""
import json, os, re, html, datetime, copy, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seo_sizes, seo_pages, seo_tools, seo_hindi as HI, seo_hindi_tools as HIT

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CONFIG = json.load(open(os.path.join(HERE, 'config.json')))
BRAND = CONFIG['brand']
SITE_URL = CONFIG['site_url'].rstrip('/')

ICONS = {
  'logo': '<path d="M13.5 2.5H6.5a2 2 0 0 0-2 2v15a2 2 0 0 0 2 2h11a2 2 0 0 0 2-2V8.5z"/><path d="M13.5 2.5v6h6"/><path d="M12 11.2c.35 1.75 1.05 2.45 2.8 2.8-1.75.35-2.45 1.05-2.8 2.8-.35-1.75-1.05-2.45-2.8-2.8 1.75-.35 2.45-1.05 2.8-2.8z" fill="currentColor"/>',
  'resume': '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/><path d="M8 13h8M8 17h5"/>',
  'compress': '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/><path d="m9 13 3 3 3-3M12 9v7"/>',
  'merge': '<rect x="3" y="3" width="11" height="14" rx="2"/><rect x="10" y="7" width="11" height="14" rx="2"/>',
  'split': '<circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M20 4 8.1 15.9M14.5 14.5 20 20M8.1 8.1 12 12"/>',
  'image': '<rect x="3" y="3" width="18" height="18" rx="3"/><circle cx="9" cy="9" r="2"/><path d="m21 15-5-5L5 21"/>',
  'resize': '<path d="M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7"/>',
  'passport': '<rect x="4" y="2" width="16" height="20" rx="3"/><circle cx="12" cy="10" r="3"/><path d="M7 18a5 5 0 0 1 10 0"/>',
  'convert': '<path d="M17 1l4 4-4 4"/><path d="M3 11V9a4 4 0 0 1 4-4h14"/><path d="M7 23l-4-4 4-4"/><path d="M21 13v2a4 4 0 0 1-4 4H3"/>',
  'pdfimg': '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/><rect x="8" y="12" width="8" height="6" rx="1"/>',
  'upload': '<path d="M12 16V4M6 10l6-6 6 6"/><path d="M4 18v2h16v-2"/>',
  'back': '<path d="M19 12H5M11 6l-6 6 6 6"/>',
  'arrow': '<path d="M5 12h14M13 6l6 6-6 6"/>',
  'search': '<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/>',
  'shield': '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/>',
  'check': '<path d="M20 6 9 17l-5-5"/>',
  'download': '<path d="M12 4v12M6 10l6 6 6-6"/><path d="M4 20h16"/>',
  'x': '<path d="M18 6 6 18M6 6l12 12"/>',
  'up': '<path d="m6 15 6-6 6 6"/>',
  'down': '<path d="m6 9 6 6 6-6"/>',
  'plus': '<path d="M12 5v14M5 12h14"/>',
  'letter': '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>',
  'word': '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/><path d="m7.5 12 1.5 6 1.5-4.5 1.5 4.5 1.5-6"/>',
  'edit': '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>',
  'form': '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M8 8h8M8 12h8M8 16h4"/><path d="m14 16 1.5 1.5L18 15"/>',
  'sign': '<path d="M3 17c3-4 5-9 7-9s-1 9 1 9 3-5 5-5-1 5 1 5 3-2 4-3"/><path d="M3 21h18"/>',
  'organize': '<rect x="3" y="3" width="7" height="9" rx="1.5"/><rect x="14" y="3" width="7" height="9" rx="1.5"/><path d="M21 16a5 5 0 0 1-9 3M12 21v-3h3"/>',
  'calc': '<rect x="4" y="2" width="16" height="20" rx="2"/><rect x="7" y="5" width="10" height="4" rx="1"/><path d="M8 13h.01M12 13h.01M16 13h.01M8 17h.01M12 17h.01M16 17h.01"/>',
  'qr': '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><path d="M14 14h3v3M21 14v.01M14 21h.01M17 21h4v-4"/>',
  'key': '<circle cx="7.5" cy="15.5" r="4.5"/><path d="m10.7 12.3 9.8-9.8M17 6l3 3M15 8l2 2"/>',
  'text': '<path d="M4 7V5h16v2M9 19h6M12 5v14"/>',
  'calendar': '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18M8 15h3v3H8z"/>',
  'keyboard': '<rect x="2" y="6" width="20" height="12" rx="2"/><path d="M6 10h.01M10 10h.01M14 10h.01M18 10h.01M7 14h10"/>',
  'lock': '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
  'unlock': '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 7.5-2"/>',
  'magic': '<path d="m4 20 11-11M13 7l4 4"/><path d="M18 2v3M16.5 3.5h3M6 3v2M5 4h2M20 13v2M19 14h2"/>',
  'percent': '<path d="M19 5 5 19"/><circle cx="6.5" cy="6.5" r="2.5"/><circle cx="17.5" cy="17.5" r="2.5"/>',
  'join': '<rect x="5" y="2" width="14" height="12" rx="2"/><circle cx="12" cy="7" r="2.2"/><path d="M5 18c2-2 3 1 5-1s3 1 5-1 2 1 4 0M5 22h14"/>',
  'chart': '<path d="M3 3v18h18"/><path d="m7 15 4-4 3 3 6-7"/><path d="M16 7h4v4"/>',
  'bank': '<path d="M3 10 12 4l9 6"/><path d="M5 10v8M9.5 10v8M14.5 10v8M19 10v8M3 21h18"/>',
  'wallet': '<rect x="3" y="6" width="18" height="14" rx="2"/><path d="M3 10h18M16 15h2"/><path d="M6 6V5a2 2 0 0 1 2-2h9"/>',
  'heart': '<path d="M12 20s-7-4.4-9-9a5 5 0 0 1 9-3 5 5 0 0 1 9 3c-2 4.6-9 9-9 9z"/>',
  'clock': '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  'ruler': '<path d="m3 17 14-14 4 4L7 21z"/><path d="m7 13 2 2M10 10l2 2M13 7l2 2"/>',
  'tax': '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/><path d="m9 17 6-6"/><circle cx="9.5" cy="11.5" r="1"/><circle cx="14.5" cy="16.5" r="1"/>',
  'numbers': '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/><path d="M10 17h1.5v-5L10 13M14 12h2.5l-2.5 5h2.5"/>',
}

def icon(name, size=24, color='currentColor', width=2.2):
    return ('<svg width="%d" height="%d" viewBox="0 0 24 24" fill="none" stroke="%s" stroke-width="%s" '
            'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">%s</svg>') % (size, size, color, width, ICONS[name])

# Tool registry: drives the homepage grid, related links and sitemap.
TOOLS = [
  dict(slug='resume-builder', name='Free resume builder', desc='25 free designs. Fill simple boxes, download a clean PDF.', icon='resume', keys='resume cv biodata job builder maker template', group='resume'),
  dict(slug='cover-letter', name='Cover letter builder', desc='Written from your resume, in the same design.', icon='letter', keys='cover letter builder application letter job letter write', group='resume'),
  dict(slug='pdf-to-word', name='PDF to Word', desc='Turn a PDF into a Word file you can edit.', icon='word', keys='pdf to word docx convert editable doc microsoft word', group='pdf', dark=True),
  dict(slug='edit-pdf', name='Edit a PDF', desc='Add text, white-out, highlight, ticks and pictures.', icon='edit', keys='edit pdf add text write on pdf whiteout white out highlight annotate typewriter', group='pdf'),
  dict(slug='fill-pdf', name='Fill a PDF form', desc='Type into any PDF form and tick boxes.', icon='form', keys='fill pdf form fillable application form type on form checkbox', group='pdf'),
  dict(slug='resize-image', name='Resize photo to KB', desc='Make a photo 20KB, 50KB, 100KB — for exam and job forms.', icon='resize', keys='resize image photo kb 20kb 50kb 100kb 200kb compress jpg reduce size signature', group='image', dark=True),
  dict(slug='compress-pdf', name='Make PDF smaller', desc='Compress a PDF to 100KB, 200KB or any size you need.', icon='compress', keys='compress pdf reduce size smaller 100kb 200kb 500kb 1mb', group='pdf'),
  dict(slug='merge-pdf', name='Join PDFs', desc='Put many PDF files together into one file.', icon='merge', keys='merge join combine pdf', group='pdf'),
  dict(slug='split-pdf', name='Split a PDF', desc='Take out only the pages you want.', icon='split', keys='split pdf extract pages remove pages cut', group='pdf'),
  dict(slug='jpg-to-pdf', name='Photos to PDF', desc='Scan homework or documents into one clean PDF.', icon='image', keys='jpg to pdf image to pdf photo png scan convert homework scanner document camera', group='pdf'),
  dict(slug='pdf-to-jpg', name='PDF to photos', desc='Save each PDF page as a JPG picture.', icon='pdfimg', keys='pdf to jpg pdf to image png convert pages', group='pdf'),
  dict(slug='sign-pdf', name='Sign a PDF', desc='Draw, type or upload your signature and place it.', icon='sign', keys='sign pdf signature esign e-sign electronic signature fill sign document', group='pdf', dark=True),
  dict(slug='organize-pdf', name='Turn & reorder pages', desc='Fix upside-down pages, change order, delete pages.', icon='organize', keys='rotate pdf pages reorder delete remove pages organize upside down sideways', group='pdf'),
  dict(slug='page-numbers', name='Add page numbers', desc='Number pages and add your name to every page.', icon='numbers', keys='page numbers pdf add name header roll number student', group='pdf'),
  dict(slug='passport-photo', name='Passport photo', desc='Crop your photo to passport size and print a sheet.', icon='passport', keys='passport photo size visa crop 35x45 2x2 print sheet', group='image'),
  dict(slug='heic-to-jpg', name='iPhone photo to JPG', desc='Change HEIC photos into normal JPG files.', icon='convert', keys='heic to jpg iphone photo convert heif', group='image'),
  dict(slug='photo-signature-joiner', name='Join photo & signature', desc='Photo + signature in one image, or add name & date under the photo.', icon='join', keys='photo signature joiner join combine merge name date exam form ssc upsc', group='exam', dark=True),
  dict(slug='signature-resize', name='Signature resize 10–20KB', desc='Clean white signature in 140×60 px or any KB for exam forms.', icon='sign', keys='signature resize 10kb 20kb 140x60 sign exam ibps sbi ssc', group='exam'),
  dict(slug='age-calculator', name='Age calculator', desc='Exact age as on any date, with exam age-limit check.', icon='calendar', keys='age calculator as on date dob birth exam eligibility years months days', group='exam'),
  dict(slug='typing-test', name='Typing test (Hindi & English)', desc='SSC-style speed test: WPM, accuracy, KDPH.', icon='keyboard', keys='typing test speed wpm hindi english ssc chsl cgl kdph practice', group='exam'),
  dict(slug='image-to-text', name='Image to text (OCR)', desc='Copy text from photos and screenshots — English & Hindi.', icon='text', keys='image to text ocr photo to text extract copy text scan picture', group='image', dark=True),
  dict(slug='remove-background', name='Remove photo background', desc='White, blue or transparent background for people photos.', icon='magic', keys='remove background bg remover white background transparent png passport', group='image'),
  dict(slug='image-converter', name='Image converter', desc='PNG to JPG, JPG to PNG, WEBP to JPG — many at once.', icon='convert', keys='image converter png to jpg jpg to png webp to jpg convert format', group='image'),
  dict(slug='qr-code-generator', name='QR code generator', desc='QR for links, UPI, WiFi and WhatsApp. Never expires.', icon='qr', keys='qr code generator upi qr wifi whatsapp link barcode', group='more'),
  dict(slug='unlock-pdf', name='Remove PDF password', desc='Unlock bank statements, e-Aadhaar and salary slips.', icon='unlock', keys='unlock pdf remove password decrypt bank statement aadhaar', group='pdf'),
  dict(slug='protect-pdf', name='Add password to PDF', desc='Lock a PDF with strong AES-256 encryption.', icon='lock', keys='protect pdf password lock encrypt secure', group='pdf'),
  dict(slug='emi-calculator', name='EMI calculator', desc='Monthly EMI, total interest and schedule for any loan.', icon='calc', keys='emi calculator loan home car personal interest mortgage', group='money'),
  dict(slug='gst-calculator', name='GST calculator', desc='Add or remove GST with CGST, SGST and IGST split.', icon='percent', keys='gst calculator add remove cgst sgst igst 18% tax', group='money'),
  dict(slug='percentage-calculator', name='Percentage calculator', desc='Marks %, discounts, % increase or decrease.', icon='percent', keys='percentage calculator marks percent discount increase cgpa', group='more'),
  dict(slug='word-counter', name='Word counter', desc='Count words and characters, change text case.', icon='text', keys='word counter character count letters case converter uppercase', group='more'),
  dict(slug='password-generator', name='Password generator', desc='Strong random passwords and easy passphrases.', icon='key', keys='password generator strong random secure passphrase', group='more'),
  dict(slug='sip-calculator', name='SIP calculator', desc='Mutual fund SIP and lumpsum returns, with step-up.', icon='chart', keys='sip calculator mutual fund lumpsum returns step up investment', group='money', dark=True),
  dict(slug='income-tax-calculator', name='Income tax calculator', desc='FY 2026-27: new vs old regime, which saves more.', icon='tax', keys='income tax calculator new regime old regime fy 2026-27 slab', group='money'),
  dict(slug='salary-calculator', name='CTC to in-hand salary', desc='Monthly take-home after PF, tax and deductions.', icon='wallet', keys='salary calculator ctc in hand take home pf', group='money'),
  dict(slug='fd-calculator', name='FD calculator', desc='Fixed deposit maturity and interest.', icon='bank', keys='fd calculator fixed deposit maturity interest bank', group='money'),
  dict(slug='rd-calculator', name='RD calculator', desc='Recurring deposit maturity amount.', icon='bank', keys='rd calculator recurring deposit post office', group='money'),
  dict(slug='ppf-calculator', name='PPF calculator', desc='Public Provident Fund maturity at 7.1%.', icon='bank', keys='ppf calculator public provident fund 7.1', group='money'),
  dict(slug='compound-interest-calculator', name='Compound interest', desc='Growth in any currency, with monthly additions.', icon='chart', keys='compound interest calculator savings growth investment', group='money'),
  dict(slug='gratuity-calculator', name='Gratuity calculator', desc='Gratuity from last salary and years of service.', icon='wallet', keys='gratuity calculator 15/26 retirement', group='money'),
  dict(slug='bmi-calculator', name='BMI calculator', desc='Body Mass Index and healthy weight range.', icon='heart', keys='bmi calculator body mass index weight height', group='more'),
  dict(slug='days-between-dates', name='Days between dates', desc='Count days, weeks, working days; add days.', icon='calendar', keys='days between dates calculator date difference count days', group='more'),
  dict(slug='unit-converter', name='Unit converter', desc='cm↔inch, kg↔lb, °C↔°F, acre↔hectare and more.', icon='ruler', keys='unit converter cm inch kg lb celsius fahrenheit feet meter acre', group='more'),
  dict(slug='tip-calculator', name='Tip & bill split', desc='Tip and each person’s share, any currency.', icon='percent', keys='tip calculator split bill restaurant', group='more'),
  dict(slug='time-zone-converter', name='Time zone converter', desc='IST to EST, PST, GMT, Dubai and more.', icon='clock', keys='time zone converter ist est pst gmt utc', group='more'),
]
TOOL_BY_SLUG = {t['slug']: t for t in TOOLS}

def rel(depth):
    return '../' * depth if depth else './'

def header(r, active, lang='en', alt=None):
    if lang == 'hi':
        sw = ('<a href="%s%s" class="lang-switch" lang="en" hreflang="en">%s</a>' % (r, alt, HI.UI['switch'])) if alt is not None else ''
        return '''<a class="skip" href="#main">%(skip)s</a>
<header class="site-header"><div class="wrap">
  <a class="logo" href="%(r)shi/" aria-label="%(brand)s"><span class="logo-mark">%(logo)s</span><span>%(b1)s<strong>%(b2)s</strong></span></a>
  <nav class="nav" aria-label="Main">
    <a href="%(r)shi/resume-builder/" class="hide-sm">%(n1)s</a><a href="%(r)shi/#tools" class="hide-sm">%(n2)s</a>%(sw)s
    <button type="button" class="text-btn" data-big-text aria-pressed="false"><span class="a1">A</span><span class="a2">A</span> %(big)s</button>
  </nav>
</div></header>''' % dict(r=r, brand=BRAND['name'], logo=icon('logo', 28, '#FFFFFF'), b1=BRAND['name_light'], b2=BRAND['name_bold'],
                          n1=HI.UI['nav_resume'], n2=HI.UI['nav_tools'], big=HI.UI['nav_bigger'], skip=HI.UI['skip'], sw=sw)
    return header_en(r, active, alt)

def header_en(r, active, alt=None):
    def nav(href, label, key, cls=''):
        cur = ' aria-current="page"' if active == key else ''
        return '<a href="%s%s" class="%s"%s>%s</a>' % (r, href, cls, cur, label)
    return '''<a class="skip" href="#main">Skip to content</a>
<header class="site-header"><div class="wrap">
  <a class="logo" href="%(r)s" aria-label="%(brand)s home"><span class="logo-mark">%(logo)s</span><span>%(b1)s<strong>%(b2)s</strong></span></a>
  <nav class="nav" aria-label="Main">
    %(n1)s%(n2)s%(n3)s
    <button type="button" class="text-btn" data-big-text aria-pressed="false"><span class="a1">A</span><span class="a2">A</span> Bigger text</button>
  </nav>
</div></header>''' % dict(r=r, brand=BRAND['name'], logo=icon('logo', 28, '#FFFFFF'), b1=BRAND['name_light'], b2=BRAND['name_bold'],
      n1=nav('resume-builder/', 'Resume', 'resume', 'hide-sm'), n2=nav('#tools', 'All tools', 'tools', 'hide-sm'),
      n3=nav('guides/', 'Guides', 'guides', 'hide-sm') + (('<a href="%s%s" class="lang-switch" lang="hi" hreflang="hi">हिंदी</a>' % (r, alt)) if alt is not None else ''))

def footer(r, lang='en'):
    if lang == 'hi':
        links = ''.join('<a href="%s%s">%s</a>' % (r, u, t) for u, t in HI.UI['footer_links'])
        sup = ('<a href="%ssupport/">%s</a>' % (r, HI.UI['support_footer'])) if SUPPORT_ON else ''
        return '''<footer class="site-footer"><div class="wrap"><div class="card">
  <span style="font-size:21px">%(b1)s<strong>%(b2)s</strong> · %(tag)s</span>
  <nav aria-label="Footer">%(links)s%(sup)s<a href="%(r)s" lang="en">English</a></nav>
  <small>© %(y)s %(brand)s. %(small)s</small>
</div></div></footer>''' % dict(r=r, b1=BRAND['name_light'], b2=BRAND['name_bold'], brand=BRAND['name'], y=datetime.date.today().year,
                                tag=HI.UI['footer_tag'], links=links, sup=sup, small=HI.UI['footer_small'])
    return footer_en(r)

def footer_en(r):
    year = datetime.date.today().year
    return '''<footer class="site-footer"><div class="wrap"><div class="card">
  <span style="font-size:21px">%(b1)s<strong>%(b2)s</strong> · %(tag)s</span>
  <nav aria-label="Footer"><a href="%(r)sresume-examples/">Resume examples</a><a href="%(r)sresume-templates/">Resume templates</a><a href="%(r)sguides/">Guides</a><a href="%(r)sabout/">About</a><a href="%(r)sprivacy/">Privacy</a><a href="%(r)scontact/">Contact</a><a href="%(r)sterms/">Terms</a><a href="%(r)sandroid-app/">Android app</a>%(sup)s</nav>
  <p class="totals-mini" data-totals-mini hidden></p>
  <small>© %(y)s %(brand)s · <a href="%(r)scontact/">hello@docaura.online</a> · Your files are processed on your own device and are never uploaded.</small>
</div></div></footer>''' % dict(r=r, b1=BRAND['name_light'], b2=BRAND['name_bold'], brand=BRAND['name'], y=year, sup=('<a href="%ssupport/">☕ Support us</a>' % r) if SUPPORT_ON else '', tag=html.escape(BRAND.get('tagline', 'free tools for everyone')))

def tool_card(t, r):
    cls = 'ic dark' if t.get('dark') else 'ic'
    col = '#FFFFFF' if t.get('dark') else '#3B2D8F'
    pop = ' data-pop="1"' if t['slug'] in POPULAR else ''
    return ('<a class="tool" href="%s%s/" data-g="%s"%s data-keys="%s"><span class="%s">%s</span>'
            '<span class="t">%s</span><span class="d">%s</span></a>') % (
        r, t['slug'], t['group'], pop, html.escape(t['name'].lower() + ' ' + t['keys']), cls, icon(t['icon'], 36, col, 2), t['name'], t['desc'])

GROUPS = [('resume', 'Resume & job'), ('exam', 'Exam & government forms'), ('pdf', 'PDF tools'), ('image', 'Photo & image tools'), ('money', 'Money & tax calculators'), ('more', 'Everyday calculators & tools')]
CHIPS = [('pop', 'Popular'), ('exam', 'Exam forms'), ('pdf', 'PDF'), ('image', 'Photo'), ('resume', 'Resume'), ('money', 'Money & tax'), ('more', 'More'), ('all', 'All tools')]
POPULAR = ['resize-image', 'compress-pdf', 'resume-builder', 'passport-photo', 'signature-resize', 'photo-signature-joiner', 'merge-pdf', 'image-to-text']

def tool_grid(r, exclude=None):
    # One grid, filtered by category chips (home.js). Without JavaScript every tool shows, grouped.
    out = []
    for g, label in GROUPS:
        cards = [tool_card(t, r) for t in TOOLS if t['group'] == g and t['slug'] != exclude]
        if cards and g == GROUPS[-1][0] and SUPPORT_ON and exclude is None:
            cards.append('<a class="tool sup-tool" href="%ssupport/" data-g="%s" data-pop="1" data-keys="support chai coffee donate tip" data-track="support-grid">'
                         '<span class="ic sup-ic">%s</span><span class="t">Buy me a chai ☕</span><span class="d">Loved DocAura? Keep it free for everyone. Any amount, no pressure. 💜</span></a>' % (r, g, CHAI_SVG))
        if cards: out.append('<h3 class="grid-h">%s</h3>' % label + ''.join(cards))
    chips = ''.join('<button type="button" class="chip-btn" data-chip="%s" aria-pressed="false">%s</button>' % (k, v) for k, v in CHIPS)
    return ('<div class="chip-row" id="tool-chips" role="toolbar" aria-label="Tool categories" hidden>%s</div>' % chips +
            '<div class="tools" id="tool-grid">' + ''.join(out) + '</div>')

def related(r, slugs):
    return '<nav class="related" aria-label="Related tools">' + ''.join(
        '<a href="%s%s/">%s</a>' % (r, s, TOOL_BY_SLUG[s]['name']) for s in slugs) + '</nav>'

# Short demo videos on our YouTube channel, shown on the matching tool page (link + VideoObject schema for video search).
VIDEOS = {
    'resize-image-to-40kb': ('0WjI7xg_3WU', 'Photo too big for exam form? Resize to 40KB free', 'A 2.4 MB photo becomes 39 KB in seconds with the free DocAura photo resizer.', 'PT28S'),
    'resize-image': ('0WjI7xg_3WU', 'Photo too big for exam form? Resize to 40KB free', 'A 2.4 MB photo becomes 39 KB in seconds with the free DocAura photo resizer.', 'PT28S'),
    'resume-builder': ('7aisDWj9ZTA', 'Make a resume in 10 minutes, free and no sign-up', 'Pick one of 25 free designs, fill in simple boxes and download a clean PDF.', 'PT32S'),
    'cover-letter': ('ZxrxF8d3SpM', 'Write a cover letter in 1 minute, free', 'DocAura drafts a cover letter from your resume in the same design. Change anything and download a PDF.', 'PT27S'),
}

def video_html(slug):
    v = VIDEOS.get(slug)
    if not v: return ''
    vid, title, desc, dur = v
    data = {'@context': 'https://schema.org', '@type': 'VideoObject', 'name': title, 'description': desc,
            'thumbnailUrl': ['https://i.ytimg.com/vi/%s/hqdefault.jpg' % vid], 'uploadDate': '2026-12-01T18:00:00+05:30',
            'duration': dur, 'contentUrl': 'https://www.youtube.com/shorts/%s' % vid, 'embedUrl': 'https://www.youtube.com/embed/%s' % vid}
    return ('<section class="section"><h2>Watch how it works</h2><div class="yt-btns"><a class="yt-btn" href="https://www.youtube.com/shorts/%s" target="_blank" rel="noopener" data-yt="short-%s">'
            '<span class="yt-ic">▶️</span><span><b>%s</b><small>30-second video on YouTube</small></span></a></div></section>'
            '<script type="application/ld+json">%s</script>') % (vid, slug, html.escape(title), json.dumps(data))

def faq_html(faqs, lang='en'):
    if not faqs: return ''
    if lang == 'hi':
        items = ''.join('<details><summary>%s</summary><p>%s</p></details>' % (html.escape(q), a) for q, a in faqs)
        return '<section class="section"><h2>%s</h2><div class="faq">%s</div></section>' % (HI.UI['faq_h'], items)
    items = ''.join('<details><summary>%s</summary><p>%s</p></details>' % (html.escape(q), a) for q, a in faqs)
    return '<section class="section"><h2>Questions people ask</h2><div class="faq">%s</div></section>' % items

def faq_schema(faqs):
    if not faqs: return ''
    data = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": html.unescape(re.sub('<[^>]+>', '', a))}} for q, a in faqs]}
    return '<script type="application/ld+json">%s</script>' % json.dumps(data)

GUIDES = []  # filled in main(): list of article metas
# Pages that work for visitors but stay out of Google: utility screens, and near-copies of a main tool
# (about 75% shared text). Fewer, richer pages are better for search and for the AdSense review.
NOINDEX = {
    'offline', 'open',
    'resize-image-to-15kb', 'resize-image-to-30kb', 'resize-image-to-40kb', 'resize-image-to-200kb', 'resize-image-to-500kb',
    'resize-signature-to-50kb',
    'compress-pdf-to-150kb', 'compress-pdf-to-300kb', 'compress-pdf-to-500kb', 'compress-pdf-to-1mb', 'compress-pdf-to-2mb',
    'jpg-to-png', 'png-to-jpg', 'webp-to-jpg', 'jpg-to-webp',
    'ist-to-est', 'ist-to-pst', 'wifi-qr-code-generator', 'celsius-to-fahrenheit', 'character-counter',
    'car-loan-emi-calculator', 'personal-loan-emi-calculator', 'lumpsum-calculator', 'reverse-gst-calculator',
    'hi/resize-image-to-10kb', 'hi/resize-image-to-100kb',
    'hi/compress-pdf-to-200kb', 'hi/compress-pdf-to-500kb', 'hi/compress-pdf-to-1mb',
}

def guide_cards(r, limit=None, exclude=None):
    items = [g for g in GUIDES if g['slug'] != exclude][:limit]
    return '<div class="guide-grid">' + ''.join(
        '<a class="guide-card" href="%s%s/"><span class="g-tag">%s</span><b>%s</b><span>%s</span></a>' % (
            r, g['slug'], html.escape(g.get('topic', 'Guide')), html.escape(g['h1']), html.escape(g['desc'])) for g in items) + '</div>'

def nice_date(iso):
    d = datetime.date.fromisoformat(iso); return '%d %s' % (d.day, d.strftime('%B %Y'))

def article_shell(meta, body, r):
    t = TOOL_BY_SLUG.get(meta.get('cta'))
    cta = ''
    if t:
        cta = ('<aside class="cta-card"><span class="ic%s">%s</span><div><b>%s</b><span>%s Free, no sign-up, works on your phone.</span></div>'
               '<a class="btn" href="%s%s/">Open the tool %s</a></aside>') % (
            ' dark' if t.get('dark') else '', icon(t['icon'], 32, '#FFFFFF' if t.get('dark') else '#3B2D8F', 2), t['name'], t['desc'], r, t['slug'], icon('arrow', 22, '#FFFFFF'))
    words = len(re.sub('<[^>]+>', ' ', body).split())
    return '''<main id="main" class="wrap narrow">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="%(r)s">Home</a> › <a href="%(r)sguides/">Guides</a></nav>
  <article class="article">
    <h1>%(h1)s</h1>
    <p class="art-meta">Updated %(date)s · %(mins)d min read</p>
    %(cta)s
    <div class="prose art-body">%(body)s</div>
    %(cta)s
  </article>
  <div class="ad-slot"></div>
  <section class="section"><h2>More helpful guides</h2>%(more)s</section>
</main>''' % dict(r=r, h1=meta['h1'], date=nice_date(meta['updated']), mins=max(2, round(words / 200)), cta=cta, body=body,
                  more=guide_cards(r, 4, meta['slug']))

def article_schema(meta, url):
    if not meta.get('article'): return ''
    data = {"@context": "https://schema.org", "@type": "Article", "headline": meta['h1'], "description": meta['desc'],
            "dateModified": meta['updated'], "datePublished": meta['published'], "mainEntityOfPage": url,
            "author": {"@type": "Organization", "name": BRAND['name']}, "publisher": {"@type": "Organization", "name": BRAND['name']},
            "image": SITE_URL + '/assets/img/share.png'}
    return '<script type="application/ld+json">%s</script>' % json.dumps(data)

def crumb_schema(meta):
    crumbs = meta.get('crumbs')
    if not crumbs and meta.get('article'):
        crumbs = [('Guides', 'guides/'), (meta['h1'], meta['slug'] + '/')]
    if not crumbs: return ''
    items = [('Home', '')] + list(crumbs)
    data = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": SITE_URL + '/' + u} for i, (n, u) in enumerate(items)]}
    return '<script type="application/ld+json">%s</script>' % json.dumps(data)

def home_schema(meta):
    if meta['slug'] not in ('', 'hi') or not SITE_URL: return ''
    data = [{"@context": "https://schema.org", "@type": "WebSite", "name": BRAND['name'], "url": SITE_URL + '/', "inLanguage": ["en", "hi"]},
            {"@context": "https://schema.org", "@type": "Organization", "name": BRAND['name'], "url": SITE_URL + '/', "logo": SITE_URL + '/assets/img/icon-512.png', "email": CONFIG['contact_email'], "contactPoint": {"@type": "ContactPoint", "contactType": "customer support", "email": CONFIG['contact_email'], "availableLanguage": ["English", "Hindi"]}}]
    return '<script type="application/ld+json">%s</script>' % json.dumps(data, ensure_ascii=False)

def tool_schema(meta, url):
    if not meta.get('tool'): return ''
    data = {"@context": "https://schema.org", "@type": "WebApplication", "name": meta['h1'], "url": url,
            "applicationCategory": "UtilitiesApplication", "operatingSystem": "Any (runs in your web browser)",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}}
    return '<script type="application/ld+json">%s</script>' % json.dumps(data)

def size_links(r, meta):
    fam = meta.get('family') or meta['slug']
    if fam not in seo_sizes.FAMILIES: return ''
    if meta.get('lang') == 'hi':
        items = HI.SIZES[fam]
        links = ''.join('<a href="%shi/%s/"%s>%s %s</a>' % (r, v['slug'], ' aria-current="page"' if 'hi/' + v['slug'] == meta['slug'] else '',
                        'PDF' if fam == 'compress-pdf' else 'फ़ोटो', v['label']) for v in items)
        return '<section class="section"><h2>%s</h2><nav class="related" aria-label="Popular sizes">%s</nav></section>' % (
            HI.UI['sizes_pdf' if fam == 'compress-pdf' else 'sizes_photo'], links)
    items = seo_sizes.FAMILIES[fam]
    word = 'PDF' if fam == 'compress-pdf' else 'photo'
    links = ''.join('<a href="%s%s/"%s>%s to %s</a>' % (r, v['slug'], ' aria-current="page"' if v['slug'] == meta['slug'] else '',
                    'Compress PDF' if fam == 'compress-pdf' else 'Resize photo', v['label']) for v in items)
    return '<section class="section"><h2>Popular %s sizes</h2><nav class="related" aria-label="Popular sizes">%s</nav></section>' % (word, links)

def apply_preset(body, kb, family):
    """Pre-select a size in the tool's size buttons (or fill the custom box)."""
    m = re.search(r'(<div class="choices" id="sizes".*?</div>)', body, re.S)
    grp = m.group(1)
    new = grp.replace('aria-pressed="true"', 'aria-pressed="false"')
    btn = 'data-value="%d" aria-pressed="false"' % kb
    if btn in new:
        new = new.replace(btn, 'data-value="%d" aria-pressed="true"' % kb)
        custom = False
    else:
        new = new.replace('data-value="custom" aria-pressed="false"', 'data-value="custom" aria-pressed="true"')
        custom = True
    body = body.replace(grp, new)
    if custom:
        body = body.replace('<div id="custom-wrap" hidden', '<div id="custom-wrap"')
        body = re.sub(r'(id="custom-kb"[^>]*value=")\d+', lambda mm: mm.group(1) + str(kb), body)
    if family == 'resize-image':
        body = body.replace('Make it 50KB', 'Make it %dKB' % kb)
    return body

def pick_choice(body, gid, val):
    m = re.search(r'(<div class="choices" id="%s".*?</div>)' % re.escape(gid), body, re.S)
    if not m: raise SystemExit('choice group %s not found' % gid)
    grp = m.group(1); new = grp.replace('aria-pressed="true"', 'aria-pressed="false"')
    btn = 'data-value="%s" aria-pressed="false"' % val
    if btn not in new: raise SystemExit('choice %s=%s not found' % (gid, val))
    return body.replace(grp, new.replace(btn, 'data-value="%s" aria-pressed="true"' % val))

def tool_variants(parsed):
    out = []
    bases = {m['slug']: (m, b) for m, b in parsed}
    for v in seo_tools.V:
        bm, bb = bases[v['base']]
        m = copy.deepcopy(bm); body = bb
        for gid, val in v.get('pick', {}).items(): body = pick_choice(body, gid, val)
        for sid, val in v.get('select', {}).items():
            m0 = re.search(r'(<select[^>]*id="%s".*?</select>)' % re.escape(sid), body, re.S)
            if not m0 or ('value="%s"' % val) not in m0.group(1): raise SystemExit('select %s=%s not found in %s' % (sid, val, v['base']))
            body = body.replace(m0.group(1), m0.group(1).replace(' selected', '').replace('value="%s"' % val, 'value="%s" selected' % val, 1))
        for iid, val in v.get('values', {}).items():
            body, n = re.subn(r'(id="%s"[^>]*?value=")[^"]*' % re.escape(iid), lambda mm: mm.group(1) + val, body)
            if not n: raise SystemExit('input %s not found in %s' % (iid, v['base']))
        m.update(slug=v['slug'], title=v['title'], desc=v['desc'], h1=v['h1'], sub=v['sub'], family=v['base'], priority='0.7')
        m['faq'] = v['faq'] + [q for q in bm.get('faq', []) if 'upload' in q[0].lower() or 'safe' in q[0].lower()][:1]
        m['howto_html'] = '<section class="section"><h2>About this tool</h2><div class="panel prose">%s</div></section>' % v['intro'] + bm.get('howto_html', '')
        out.append((m, body))
    return out

def variant_links(r, meta):
    base = meta.get('family') if meta.get('family') in seo_tools.BY_BASE else (meta['slug'] if meta['slug'] in seo_tools.BY_BASE else None)
    if not base or meta.get('lang') == 'hi': return ''
    items = [(base, TOOL_BY_SLUG[base]['name'])] + [(v['slug'], v['link']) for v in seo_tools.BY_BASE[base]]
    links = ''.join('<a href="%s%s/"%s>%s</a>' % (r, s, ' aria-current="page"' if s == meta['slug'] else '', html.escape(t)) for s, t in items)
    return '<section class="section"><h2>Popular uses</h2><nav class="related" aria-label="Popular uses">%s</nav></section>' % links

def size_variants(parsed):
    out = []
    bases = {m['slug']: (m, b) for m, b in parsed}
    for fam, items in seo_sizes.FAMILIES.items():
        bm, bb = bases[fam]
        for v in items:
            m = copy.deepcopy(bm)
            what = 'PDF' if fam == 'compress-pdf' else 'photo'
            m.update(slug=v['slug'], title=v['title'], desc=v['desc'], family=fam, priority='0.7',
                     h1=('Compress PDF to ' if fam == 'compress-pdf' else 'Resize photo to ') + v['label'],
                     sub=('Make your PDF smaller than %s in one tap — for forms, portals and email.' if fam == 'compress-pdf'
                          else 'Make any photo or signature smaller than %s — for exam, job and government forms.') % v['label'])
            m['faq'] = v['faq'] + [q for q in bm.get('faq', []) if 'safe' in q[0].lower() or 'uploaded' in q[0].lower()][:1]
            uses = ''.join('<li>%s</li>' % u for u in v['uses'])
            m['howto_html'] = ('<section class="section"><h2>Where you need a %s under %s</h2><div class="panel prose"><ul>%s</ul>%s</div></section>'
                               % (what, v['label'], uses, v['tips'])) + bm.get('howto_html', '')
            out.append((m, apply_preset(bb, v['kb'], fam)))
    return out

# ---------- Hindi pages ----------
HI_ALT = {}   # english slug -> hindi slug (for hreflang + language switch)

def hindi_pages(parsed):
    out = []
    bases = {m['slug']: (m, b) for m, b in parsed}
    chk = lambda: icon('check', 18, '#1D6B45', 3)
    # tool size pages
    for fam, items in HI.SIZES.items():
        bm, bb = bases[fam]
        for v in items:
            body = apply_preset(bb, v['kb'], fam)
            for pair in HI.BODY[fam]:
                en, hi_txt = pair[0], pair[1]
                if en in body: body = body.replace(en, hi_txt)
                elif len(pair) < 3: raise SystemExit('Hindi text not found in %s: %s' % (fam, en))
            if fam == 'resize-image':
                body = re.sub(r'Make it \d+KB', '%dKB बनाएं' % v['kb'], body)
            uses = ''.join('<li>%s</li>' % u for u in v['uses'])
            what = 'PDF' if fam == 'compress-pdf' else 'फ़ोटो'
            ht, steps = HI.HOWTO[fam]
            how = ('<section class="section"><h2>कहाँ चाहिए %s %s से कम?</h2><div class="panel prose"><ul>%s</ul>%s</div></section>' % (what, v['label'], uses, v['tips'])
                   + '<section class="section"><h2>%s</h2><div class="steps">%s</div></section>' % (ht, ''.join(
                       '<div class="step"><span class="num">%d</span><b>%s</b><span>%s</span></div>' % (i + 1, a, b) for i, (a, b) in enumerate(steps))))
            others = [x for x in HI.SIZES['compress-pdf' if fam == 'resize-image' else 'resize-image']]
            rel = '<nav class="related" aria-label="Related tools">' + ''.join(
                '<a href="{{R}}hi/%s/">%s %s</a>' % (x['slug'], 'PDF' if fam == 'resize-image' else 'फ़ोटो', x['label']) for x in others) + \
                '<a href="{{R}}hi/resume-builder/">फ़्री रिज़्यूमे बिल्डर</a><a href="{{R}}#tools" lang="en">All tools (English)</a></nav>'
            m = copy.deepcopy(bm)
            m.update(slug='hi/' + v['slug'], lang='hi', alt_en=v['slug'], family=fam, priority='0.7', title=v['title'], desc=v['desc'],
                     h1=v['h1'], sub=v['sub'], steps=HI.STEPS[fam], faq=v['faq'] + [HI.PRIVACY_FAQ[fam]], howto_html=how, related_html=rel)
            HI_ALT[v['slug']] = 'hi/' + v['slug']
            out.append((m, body))
    # exam tools in Hindi (same working tool, Hindi text)
    for slug, v in HIT.TOOLS.items():
        bm, bb = bases[slug]
        body = bb
        for gid, val in v.get('pick', {}).items(): body = pick_choice(body, gid, val)
        for en, hi_txt in v['body']:
            if en not in body: raise SystemExit('Hindi text not found in %s: %s' % (slug, en))
            body = body.replace(en, hi_txt)
        ht, steps = v['howto']
        how = '<section class="section"><h2>%s</h2><div class="steps">%s</div></section>' % (ht, ''.join(
            '<div class="step"><span class="num">%d</span><b>%s</b><span>%s</span></div>' % (i + 1, a, b) for i, (a, b) in enumerate(steps)))
        rel = '<nav class="related" aria-label="Related tools">' + ''.join('<a href="{{R}}hi/%s/">%s</a>' % (k, HIT.TOOLS[k]['h1']) for k in HIT.TOOLS if k != slug) + \
              '<a href="{{R}}hi/resize-image-to-20kb/">फ़ोटो 20KB</a><a href="{{R}}hi/">सभी हिंदी टूल्स</a></nav>'
        m = copy.deepcopy(bm)
        m.update(slug='hi/' + slug, lang='hi', alt_en=slug, priority='0.7', title=v['title'], desc=v['desc'], h1=v['h1'], sub=v['sub'],
                 steps=v['steps'], faq=v['faq'], howto_html=how, related_html=rel)
        m.pop('family', None)
        HI_ALT[slug] = 'hi/' + slug
        out.append((m, body))
    # resume page
    R = HI.RESUME
    body = """<main id="main" class="wrap narrow">
  <div class="tool-head"><a class="back" href="{{R}}hi/" aria-label="%(back)s">{{ICON:back:26:#3B2D8F}}</a><h1>%(h1)s</h1></div>
  <p class="tool-sub">25 फ़्री डिज़ाइन में से चुनें, आसान बॉक्स भरें और साफ़ PDF डाउनलोड करें। <b>कोई लॉगिन नहीं, कोई वॉटरमार्क नहीं। पहला डाउनलोड फ़्री, फिर ₹10 में 2।</b></p>
  <p class="promise">%(promise)s</p>
  <div class="panel" style="display:flex;flex-direction:column;gap:18px">
    <a class="btn btn-big" href="{{R}}resume-builder/">रिज़्यूमे बनाना शुरू करें {{ICON:arrow:26:#FFFFFF}}</a>
    <a class="btn btn-light" href="{{R}}resume-builder/?example=fresher&amp;design=fresher">फ़्रेशर का तैयार उदाहरण खोलें</a>
    <p class="hint" style="margin:0">रिज़्यूमे अंग्रेज़ी में बनता है, क्योंकि ज़्यादातर कंपनियां और जॉब पोर्टल अंग्रेज़ी रिज़्यूमे ही मांगते हैं। बॉक्स बहुत आसान अंग्रेज़ी में हैं।</p>
  </div>
  <div class="ad-slot"></div>
  <section class="section"><h2>3 आसान स्टेप में रिज़्यूमे</h2><div class="steps">
    <div class="step"><span class="num">1</span><b>डिज़ाइन चुनें</b><span>25 फ़्री डिज़ाइन — फ़्रेशर, Harvard, मॉडर्न, फ़ोटो वाले भी।</span></div>
    <div class="step"><span class="num">2</span><b>अपनी जानकारी भरें</b><span>नाम, पढ़ाई, अनुभव और स्किल्स। रिज़्यूमे लाइव बदलता दिखता है।</span></div>
    <div class="step"><span class="num">3</span><b>PDF डाउनलोड करें</b><span>साफ़ PDF, जो जॉब पोर्टल (ATS) भी पढ़ सकें। कोई वॉटरमार्क नहीं।</span></div>
  </div></section>
  <section class="section"><h2>फ़्रेशर रिज़्यूमे के लिए टिप्स</h2><div class="panel prose"><ul>
    <li><b>पढ़ाई सबसे ऊपर रखें</b> — डिग्री, कॉलेज, साल और CGPA / प्रतिशत।</li>
    <li><b>प्रोजेक्ट और इंटर्नशिप</b> को नौकरी की तरह लिखें, नंबर के साथ — जैसे “4 लोगों की टीम के साथ ऐप बनाया”।</li>
    <li><b>जॉब विज्ञापन वाले शब्द</b> इस्तेमाल करें। बिल्डर का “Job match checker” बताता है कौन सी स्किल्स छूट रही हैं।</li>
    <li><b>एक पेज</b> काफ़ी है।</li>
  </ul></div></section>
  %(faq)s
  <section class="section"><h2>%(other)s</h2><nav class="related"><a href="{{R}}hi/resize-image-to-20kb/">फ़ोटो 20KB</a><a href="{{R}}hi/resize-image-to-50kb/">फ़ोटो 50KB</a><a href="{{R}}hi/compress-pdf-to-200kb/">PDF 200KB</a><a href="{{R}}resume-examples/" lang="en">Resume examples (English)</a></nav></section>
</main>""" % dict(back=HI.UI['back'], h1=R['h1'], promise=''.join('<span>{{ICON:check:18:#1D6B45}} %s</span>' % t for t in ['पहला डाउनलोड फ़्री', 'कोई वॉटरमार्क नहीं', 'कोई लॉगिन नहीं', 'PDF डाउनलोड']),
                  faq=faq_html(R['faq'], 'hi'), other=HI.UI['other_h'])
    out.append((dict(slug=R['slug'], lang='hi', alt_en='resume-builder', title=R['title'], desc=R['desc'], priority='0.7', faq=R['faq']), body))
    HI_ALT['resume-builder'] = R['slug']
    # Hindi homepage
    cards = []
    for fam, items in (('resize-image', HI.SIZES['resize-image']), ('compress-pdf', HI.SIZES['compress-pdf'])):
        t = TOOL_BY_SLUG[fam]
        for v in items:
            name = ('फ़ोटो को %s करें' if fam == 'resize-image' else 'PDF को %s करें') % v['label']
            cards.append('<a class="tool" href="{{R}}hi/%s/" data-keys="%s"><span class="ic%s">%s</span><span class="t">%s</span><span class="d">%s</span></a>' % (
                v['slug'], html.escape(name + ' ' + v['slug'].replace('-', ' ') + ' ' + t['keys']), ' dark' if t.get('dark') else '',
                icon(t['icon'], 36, '#FFFFFF' if t.get('dark') else '#3B2D8F', 2), name, html.escape(v['sub'])))
    cards.insert(4, '<a class="tool" href="{{R}}hi/resume-builder/" data-keys="resume cv रिज़्यूमे बायोडाटा builder"><span class="ic">%s</span><span class="t">फ़्री रिज़्यूमे बिल्डर</span><span class="d">25 फ़्री डिज़ाइन, साफ़ PDF — बिना वॉटरमार्क।</span></a>' % icon('resume', 36, '#3B2D8F', 2))
    for k, v in HIT.TOOLS.items():
        t = TOOL_BY_SLUG[k]
        cards.append('<a class="tool" href="{{R}}hi/%s/" data-keys="%s"><span class="ic">%s</span><span class="t">%s</span><span class="d">%s</span></a>' % (
            k, html.escape(v['h1'] + ' ' + t['keys']), icon(t['icon'], 36, '#3B2D8F', 2), v['h1'], html.escape(v['sub'][:70].rsplit(' ', 1)[0] + '…')))
    if SUPPORT_ON:
        cards.insert(6, '<a class="tool sup-tool" href="{{R}}support/" data-keys="support chai चाय सपोर्ट" data-track="support-grid"><span class="ic sup-ic">' + CHAI_SVG + '</span><span class="t">मुझे चाय पिलाएं</span><span class="d">DocAura पसंद आया? अपनी मर्ज़ी से कुछ भी दें। 💜</span></a>')
    home = """<main id="main">
<section class="yt-strip" id="yt-strip" hidden aria-labelledby="yt-h"><div class="wrap"><div class="yt-card">
  <button type="button" class="yt-close" id="yt-close" aria-label="बंद करें">×</button>
  <p class="yt-hi" id="yt-h">👋 YouTube वीडियो से आए हैं? <b>यहाँ से शुरू करें:</b></p>
  <div class="yt-btns">
    <a class="yt-btn" href="{{R}}hi/resize-image-to-20kb/" data-yt="photo-20kb"><span class="yt-ic">📸</span><span><b>फ़ोटो को 20KB करें</b><small>परीक्षा और नौकरी के फ़ॉर्म</small></span></a>
    <a class="yt-btn" href="{{R}}hi/compress-pdf-to-200kb/" data-yt="pdf-200kb"><span class="yt-ic">📄</span><span><b>PDF को 200KB करें</b><small>फ़्री PDF एडिटर</small></span></a>
    <a class="yt-btn" href="{{R}}hi/resume-builder/" data-yt="resume"><span class="yt-ic">📝</span><span><b>फ़्री रिज़्यूमे</b><small>बिना लॉगिन, बिना वॉटरमार्क</small></span></a>
  </div>
</div></div></section>
<section class="hero"><div class="wrap"><div class="card-pink">
  <span class="chip">{{ICON:shield:22:#3B2D8F}} आपकी फ़ाइलें आपके फ़ोन या कंप्यूटर से बाहर नहीं जातीं</span>
  <h1>आज आप क्या करना चाहते हैं?</h1>
  <p><b>फ़ोटो, PDF और रिज़्यूमे के फ़्री टूल्स।</b> कोई साइन-अप नहीं। कोई वॉटरमार्क नहीं। बस टूल चुनें और बड़ा बटन दबाएं।</p>
  <form class="search" role="search" id="find-form">
    <label for="find" class="sr-only">टूल खोजें</label>
    <input id="find" type="search" autocomplete="off" placeholder="जैसे: फ़ोटो 20KB">
    <button class="btn" type="submit">{{ICON:search:24:#FFFFFF}} खोजें</button>
  </form>
</div></div></section>
<section class="section" id="tools" aria-labelledby="tools-h"><div class="wrap">
  <h2 id="tools-h">सबसे ज़्यादा इस्तेमाल होने वाले टूल्स</h2>
  <p class="lead">किसी भी कार्ड पर टैप करें। सब कुछ फ़्री है।</p>
  <div class="tools" id="tool-grid">%(cards)s</div>
  <p class="no-match" id="no-match" hidden>ऐसा कोई टूल नहीं मिला। “फ़ोटो”, “PDF” या “रिज़्यूमे” लिखकर देखें।</p>
  <p class="lead" style="margin-top:22px">और टूल्स — PDF जोड़ें, साइन करें, पासपोर्ट फ़ोटो, PDF to Word — <a href="{{R}}#tools" lang="en">सभी टूल्स देखें (English)</a></p>
</div></section>
<div class="ad-slot"></div>
<section class="section"><div class="wrap">
  <h2>1, 2, 3 जितना आसान</h2>
  <div class="steps">
    <div class="step"><span class="num">1</span><b>फ़ाइल चुनें</b><span>बड़े बॉक्स पर टैप करें और फ़ोन से फ़ोटो या PDF चुनें।</span></div>
    <div class="step"><span class="num">2</span><b>बटन दबाएं</b><span>एक बड़ा बटन कुछ सेकंड में काम कर देता है।</span></div>
    <div class="step"><span class="num">3</span><b>डाउनलोड करें</b><span>नई फ़ाइल सीधे आपके फ़ोन में सेव हो जाती है।</span></div>
  </div>
</div></section>
<section class="section"><div class="wrap">
  <h2>लोग DocAura पर भरोसा क्यों करते हैं</h2>
  <div class="steps">
    <div class="step">{{ICON:shield:40:#3B2D8F}}<b>पूरी तरह प्राइवेट</b><span>फ़ाइलें आपके अपने ब्राउज़र में प्रोसेस होती हैं। हम उन्हें कभी नहीं देखते, कुछ भी अपलोड नहीं होता।</span></div>
    <div class="step">{{ICON:check:40:#3B2D8F}}<b>फ़्री और ईमानदार</b><span>कोई साइन-अप नहीं, कोई वॉटरमार्क नहीं। सभी टूल फ़्री हैं; सिर्फ़ रिज़्यूमे के ज़्यादा डाउनलोड पर थोड़ा शुल्क (पहला फ़्री) — शुरू में ही बताया जाता है।</span></div>
    <div class="step">{{ICON:resize:40:#3B2D8F}}<b>इस्तेमाल में आसान</b><span>बड़े बटन, आसान शब्द और ऊपर “बड़ा टेक्स्ट” बटन।</span></div>
  </div>
</div></section>
</main>""" % dict(cards=''.join(cards))
    out.append((dict(slug='hi', lang='hi', alt_en='', title=HI.HOME['title'], desc=HI.HOME['desc'], priority='0.9', scripts=['assets/js/home.js']), home))
    HI_ALT[''] = 'hi'
    return out

def tool_shell(meta, body, r):
    """Standard tool page: back button, title, steps, panel, ad, how-to, faq, related."""
    slug = meta['slug']
    hi = meta.get('lang') == 'hi'
    steps = meta.get('steps', ['Choose file', 'Pick options', 'Download'])
    ps = '<div class="progress-steps" aria-hidden="true">' + '<span class="bar"></span>'.join(
        '<span class="ps%s" data-step="%d"><span class="dot">%d</span><span class="lbl">%s</span></span>' % (' on cur' if i == 0 else '', i + 1, i + 1, s)
        for i, s in enumerate(steps)) + '</div>'
    gslug = meta.get('family', slug)
    rel_slugs = meta.get('related') or [t['slug'] for t in TOOLS if t['slug'] != slug][:4]
    return '''<main id="main" class="wrap narrow">
  <div class="tool-head"><a class="back" href="%(home)s" aria-label="%(backl)s">%(back)s</a><h1>%(h1)s</h1></div>
  <p class="tool-sub">%(sub)s</p>
  <p class="promise">%(promise)s</p>
  %(chip)s
  %(ps)s
  %(body)s
  %(support)s
  %(sizes)s
  %(video)s
  <div class="ad-slot"></div>
  %(howto)s
  %(faq)s
  %(guide)s
  <section class="section"><h2>%(otherh)s</h2>%(related)s</section>
</main>''' % dict(r=r, home=(r + 'hi/') if hi else r, backl=HI.UI['back'] if hi else 'Back to all tools',
                  promise=''.join('<span>%s %s</span>' % (icon('check', 18, '#1D6B45', 3), t) for t in (HI.UI['promise'] if hi else ['No daily limit', 'No watermark', 'No sign-up', 'Files never uploaded'])),
                  otherh=HI.UI['other_h'] if hi else 'Other free tools', back=icon('back', 26, '#3B2D8F', 2.6), h1=meta['h1'], sub=meta.get('sub', ''), ps=ps, body=body, chk=icon('check', 18, '#1D6B45', 3), guide='' if hi else (('<section class="section"><h2>Learn more</h2><div class="guide-grid">' + ''.join('<a class="guide-card" href="%s%s/"><span class="g-tag">Guide</span><b>%s</b><span>%s</span></a>' % (r, g['slug'], html.escape(g['h1']), html.escape(g['desc'])) for g in GUIDES if g.get('cta') == gslug) + '</div></section>') if any(g.get('cta') == gslug for g in GUIDES) else ''),
                  support=support_html(r, 'after', meta.get('lang', 'en')), chip=sup_chip(r, hi), sizes=size_links(r, meta) + variant_links(r, meta), video='' if hi else video_html(slug), howto=meta.get('howto_html', ''), faq=faq_html(meta.get('faq'), meta.get('lang', 'en')),
                  related=meta['related_html'] if hi and meta.get('related_html') else related(r, rel_slugs))

ADS_ON = bool(CONFIG.get('adsense_client'))
UMAMI_ID = CONFIG.get('umami_website_id', '').strip().lower()
GOOGLE_ID = CONFIG.get('google_client_id', '').strip()  # Google sign-in for paid resume users (optional)
if GOOGLE_ID and not re.fullmatch(r'[0-9a-z-]+\.apps\.googleusercontent\.com', GOOGLE_ID): raise SystemExit('google_client_id looks wrong')
STATS_URL = CONFIG.get('stats_url', '').strip().rstrip('/')
if STATS_URL and not re.fullmatch(r'https://[a-z0-9.-]+', STATS_URL): raise SystemExit('stats_url must be https://host')
if UMAMI_ID and not re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', UMAMI_ID):
    raise SystemExit('umami_website_id must look like 1234abcd-12ab-34cd-56ef-1234567890ab')
CF_TOKEN = re.sub(r'[^0-9a-fA-F]', '', CONFIG.get('cf_analytics_token', ''))  # Cloudflare Web Analytics (cookie-free visit counts)

ANALYTICS_NOTE = ('<p>We count visits and which tools are used with <a href="https://umami.is/" rel="noopener noreferrer">Umami</a>, a privacy-first service. '
    'It uses no cookies and does not collect your personal data. It records things like which page was opened, which tool or option was chosen (for example “200KB”), whether a download happened, and roughly which country the visit came from. '
    'It never receives your files, their names or anything you type &mdash; your files stay inside your browser.</p>') if UMAMI_ID else ('<p>We count visits with <a href="https://www.cloudflare.com/web-analytics/" rel="noopener noreferrer">Cloudflare Web Analytics</a>, a privacy-first service. '
    'It uses no cookies and does not collect your personal data. It only tells us things like how many people visited, which pages they opened and roughly which country they came from. '
    'It never sees your files &mdash; they stay inside your browser.</p>') if CF_TOKEN else (
    '<p>We do not currently use any analytics or tracking. If we add privacy-friendly visit counting in the future, it will never include the content of your files, and we will update this page.</p>')

# ---------- Optional "Buy me a chai" support (only shown when a UPI id or Buy Me a Coffee name is set) ----------
SUP_UPI = CONFIG.get('support_upi', '').strip()
SUP_BMC = re.sub(r'[^A-Za-z0-9_-]', '', CONFIG.get('support_bmc', ''))
if SUP_UPI and not re.fullmatch(r'[A-Za-z0-9._-]{2,256}@[A-Za-z][A-Za-z0-9.-]{1,64}', SUP_UPI):
    raise SystemExit('support_upi must look like name@bank')
SUP_KOFI = re.sub(r'[^A-Za-z0-9_]', '', CONFIG.get('support_kofi', ''))
SUP_PAYPAL = re.sub(r'[^A-Za-z0-9_-]', '', CONFIG.get('support_paypal', ''))
# One "from abroad" link for visitors outside India (cards / PayPal): Ko-fi, else PayPal.me, else Buy Me a Coffee
ABROAD_URL = ('https://ko-fi.com/' + SUP_KOFI) if SUP_KOFI else ('https://paypal.me/' + SUP_PAYPAL) if SUP_PAYPAL else ('https://buymeacoffee.com/' + SUP_BMC) if SUP_BMC else ''
ABROAD_NAME = 'Ko-fi' if SUP_KOFI else 'PayPal' if SUP_PAYPAL else 'Buy Me a Coffee'
SUPPORT_ON = bool(SUP_UPI or ABROAD_URL)

# Animated "cutting chai" glass: amber tea, foam, rising steam (animated in style.css)
CHAI_SVG = ('<svg class="chai" viewBox="0 0 64 64" aria-hidden="true">'
  '<defs><linearGradient id="chaiTea" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#E9A25A"/><stop offset="1" stop-color="#B8611F"/></linearGradient></defs>'
  '<g class="steam" fill="none" stroke-linecap="round" stroke-width="3">'
  '<path class="s1" d="M25 23c-4-4 4-7 0-12"/><path class="s2" d="M32 21c-4-4 4-8 0-14"/><path class="s3" d="M39 23c-4-4 4-7 0-12"/></g>'
  '<path class="glass" d="M17 26h30l-3.6 29.2a3 3 0 0 1-3 2.8H23.6a3 3 0 0 1-3-2.8z"/>'
  '<path class="tea" d="M18.4 33h27.2l-2.6 21.6a2.4 2.4 0 0 1-2.4 2.1H23.4a2.4 2.4 0 0 1-2.4-2.1z" fill="url(#chaiTea)"/>'
  '<ellipse class="foam" cx="32" cy="33" rx="13.6" ry="2.4"/>'
  '<path class="ridges" d="M24 36l1 18M32 36v19M40 36l-1 18"/>'
  '<path class="shine" d="M21.5 29l2.4 22"/>'
  '</svg>')

# Cute original scene: the DocAura mascot (a smiling document) pours chai for a puppy. Animated in style.css.
CHAI_SCENE = ('<svg class="chai-scene" viewBox="0 0 220 170" role="img" aria-label="The DocAura mascot pouring a cup of chai, with a happy puppy">'
  '<defs><linearGradient id="csTea" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#EBA65C"/><stop offset="1" stop-color="#B45D1D"/></linearGradient>'
  '<linearGradient id="csKettle" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F1F3F7"/><stop offset=".55" stop-color="#C3C9D3"/><stop offset="1" stop-color="#8E97A6"/></linearGradient>'
  '<clipPath id="csGlass1"><path d="M121 112h26l-3 34a2.5 2.5 0 0 1-2.5 2.2h-15a2.5 2.5 0 0 1-2.5-2.2z"/></clipPath></defs>'
  # tray
  '<ellipse cx="128" cy="152" rx="62" ry="9" fill="#9C5B22"/><ellipse cx="128" cy="149" rx="60" ry="8" fill="#C98A4B"/>'
  # glass 2 (full) + steam
  '<path d="M156 117h22l-2.6 29a2.4 2.4 0 0 1-2.4 2.1h-12a2.4 2.4 0 0 1-2.4-2.1z" fill="rgba(255,255,255,.7)" stroke="#D2A777" stroke-width="1.4"/>'
  '<path d="M157.4 124h19.2l-2 21.6a2 2 0 0 1-2 1.8h-11.2a2 2 0 0 1-2-1.8z" fill="url(#csTea)"/><ellipse cx="167" cy="124" rx="9.6" ry="1.8" fill="#F6DDB8"/>'
  '<g class="cs-steam2" fill="none" stroke="#B9AAE6" stroke-width="2.4" stroke-linecap="round"><path d="M163 114c-3-3 3-5 0-9"/><path d="M171 114c-3-3 3-5 0-9"/></g>'
  # glass 1 (being filled)
  '<g clip-path="url(#csGlass1)"><rect class="cs-fill" x="118" y="112" width="34" height="37" fill="url(#csTea)"/></g>'
  '<path d="M121 112h26l-3 34a2.5 2.5 0 0 1-2.5 2.2h-15a2.5 2.5 0 0 1-2.5-2.2z" fill="none" stroke="#D2A777" stroke-width="1.6"/>'
  '<path d="M124.5 116l2 28" stroke="rgba(255,255,255,.85)" stroke-width="1.8" stroke-linecap="round"/>'
  '<g class="cs-steam1" fill="none" stroke="#B9AAE6" stroke-width="2.4" stroke-linecap="round"><path d="M130 108c-3-3 3-5 0-9"/><path d="M138 108c-3-3 3-5 0-9"/></g>'
  # tea stream
  '<path class="cs-stream" d="M131 74c2 10 2 22 3 40" fill="none" stroke="#C8702A" stroke-width="3.2" stroke-linecap="round"/>'
  # puppy (behind tray, right)
  '<g class="cs-pup"><path class="cs-tail" d="M206 128c8-4 10-12 6-18" fill="none" stroke="#D9A86C" stroke-width="5" stroke-linecap="round"/>'
  '<ellipse cx="198" cy="136" rx="14" ry="11" fill="#EBC48F"/>'
  '<g class="cs-head"><circle cx="196" cy="112" r="14" fill="#F2D3A6"/><path d="M184 102c-6 2-8 12-4 18 3-4 5-9 6-14z" fill="#8A5A2B"/><path d="M208 102c6 2 8 12 4 18-3-4-5-9-6-14z" fill="#8A5A2B"/>'
  '<ellipse cx="200" cy="108" rx="6" ry="5" fill="#8A5A2B" opacity=".35"/>'
  '<circle class="cs-eye" cx="191" cy="110" r="2" fill="#2B1B10"/><circle class="cs-eye" cx="201" cy="110" r="2" fill="#2B1B10"/>'
  '<ellipse cx="196" cy="117" rx="3" ry="2.2" fill="#2B1B10"/><path d="M193 120c1.5 2 4.5 2 6 0" fill="none" stroke="#2B1B10" stroke-width="1.4" stroke-linecap="round"/>'
  '<path class="cs-tongue" d="M195 121h3v3a1.5 1.5 0 0 1-3 0z" fill="#F08DAE"/></g></g>'
  # mascot: a smiling DocAura document
  '<g class="cs-doc"><rect x="16" y="46" width="66" height="88" rx="14" fill="#fff" stroke="#3B2D8F" stroke-width="3"/>'
  '<path d="M62 46h6a14 14 0 0 1 14 14v6H70a8 8 0 0 1-8-8z" fill="#E9E4FA" stroke="#3B2D8F" stroke-width="3" stroke-linejoin="round"/>'
  '<path d="M49 106c.6 3 1.8 4.2 4.8 4.8-3 .6-4.2 1.8-4.8 4.8-.6-3-1.8-4.2-4.8-4.8 3-.6 4.2-1.8 4.8-4.8z" fill="#F08DAE"/>'
  '<g class="cs-blink"><ellipse cx="38" cy="80" rx="3.6" ry="4.6" fill="#2A1F70"/><ellipse cx="58" cy="80" rx="3.6" ry="4.6" fill="#2A1F70"/>'
  '<circle cx="39.3" cy="78.4" r="1.2" fill="#fff"/><circle cx="59.3" cy="78.4" r="1.2" fill="#fff"/></g>'
  '<circle cx="31" cy="89" r="4" fill="#F7C1D3"/><circle cx="65" cy="89" r="4" fill="#F7C1D3"/>'
  '<path d="M41 90c3.5 4 10.5 4 14 0" fill="none" stroke="#2A1F70" stroke-width="2.6" stroke-linecap="round"/>'
  '<path d="M26 134v8M70 134v8" stroke="#3B2D8F" stroke-width="4" stroke-linecap="round"/>'
  '<path d="M19 100c-8 2-9 12-4 16" fill="none" stroke="#3B2D8F" stroke-width="4" stroke-linecap="round"/></g>'
  # arm + kettle (tilts to pour)
  '<g class="cs-kettle"><path d="M80 98c8-2 14-8 18-15" fill="none" stroke="#3B2D8F" stroke-width="4" stroke-linecap="round"/>'
  '<path d="M96 60c-6 0-9 8-7 16" fill="none" stroke="#5A6271" stroke-width="4" stroke-linecap="round"/>'
  '<path d="M94 70c0-9 8-14 18-14s18 5 18 14v10c0 8-8 13-18 13s-18-5-18-13z" fill="url(#csKettle)" stroke="#6E7685" stroke-width="2"/>'
  '<path d="M128 74c5-1 6-3 8-6l2 2c-2 4-4 7-9 9z" fill="#B7BEC9" stroke="#6E7685" stroke-width="1.6" stroke-linejoin="round"/>'
  '<ellipse cx="112" cy="57" rx="10" ry="3" fill="#D8DDE5" stroke="#6E7685" stroke-width="1.6"/><circle cx="112" cy="52.5" r="2.6" fill="#6E7685"/>'
  '<path d="M100 66c2-4 6-6 10-6" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" opacity=".9"/></g>'
  '</svg>')

def upi_link(note='Chai for DocAura'):
    from urllib.parse import quote
    return 'upi://pay?pa=%s&pn=%s&cu=INR&tn=%s' % (quote(SUP_UPI, safe='@.'), quote(BRAND['name']), quote(note))

def write_upi_qr():
    """QR code (SVG) that opens any UPI app with our id - amount left to the giver."""
    if not SUP_UPI: return
    import qrcode, qrcode.image.svg
    img = qrcode.make(upi_link(), image_factory=qrcode.image.svg.SvgPathImage, box_size=10, border=2)
    img.save(os.path.join(ROOT, 'assets', 'img', 'upi-qr.svg'))
    if ABROAD_URL:
        qrcode.make(ABROAD_URL, image_factory=qrcode.image.svg.SvgPathImage, box_size=10, border=2).save(os.path.join(ROOT, 'assets', 'img', 'abroad-qr.svg'))

def share_html(lang='en'):
    """Shown after a download: share with a friend (WhatsApp, Telegram, copy) and install as an app."""
    hi = lang == 'hi'
    t = (('मदद मिली? किसी दोस्त को भेजें 💜', 'जो फ़ॉर्म भर रहा है या नौकरी ढूंढ रहा है, उसके काम आएगा।', 'WhatsApp पर भेजें', 'Telegram', 'लिंक कॉपी करें', 'शेयर करें', '📲 ऐप की तरह इंस्टॉल करें')
         if hi else ('Helped you? Share it with a friend 💜', 'Someone you know is filling a form or applying for a job right now.', 'Send on WhatsApp', 'Telegram', 'Copy link', 'Share…', '📲 Install DocAura app'))
    return ('<aside class="share-after" data-share-after hidden aria-label="%s"><div class="sh-text"><b>%s</b><span>%s</span></div>'
            '<div class="sh-btns"><a class="btn sh-wa" data-share="whatsapp" href="#" target="_blank" rel="noopener noreferrer">%s</a>'
            '<a class="btn btn-light sh-tg" data-share="telegram" href="#" target="_blank" rel="noopener noreferrer">%s</a>'
            '<button type="button" class="btn btn-light" data-share="copy">%s</button>'
            '<button type="button" class="btn btn-light" data-share="native" hidden>%s</button>'
            '<button type="button" class="btn btn-light" data-install hidden>%s</button></div></aside>') % ((t[0],) + t)

def sup_chip(r, hi=False):
    """Small, friendly 'buy me a chai' note shown near the top of every tool page."""
    if not SUPPORT_ON: return ''
    if hi:
        return ('<a class="sup-chip" href="%ssupport/" data-track="support-chip"><span class="sup-chip-ic" aria-hidden="true">☕</span>'
                '<span>हमेशा फ़्री, आप जैसे अच्छे लोगों की वजह से। <b>मुझे एक चाय पिलाएं</b></span></a>') % r
    return ('<a class="sup-chip" href="%ssupport/" data-track="support-chip"><span class="sup-chip-ic" aria-hidden="true">☕</span>'
            '<span>Free forever, kept alive by kind people. <b>Buy me a chai</b></span></a>') % r

def support_html(r, kind, lang='en'):
    """kind: 'after' (shown after a download), 'full' (support page), 'home' (home page teaser)."""
    if kind == 'after': return share_html(lang) + support_after(r, lang)
    return support_inner(r, kind, lang)

def support_after(r, lang='en'):
    return support_inner(r, 'after', lang)

def support_inner(r, kind, lang='en'):
    if not SUPPORT_ON: return ''
    if lang == 'hi' and kind == 'after':
        btn = ('<a class="btn sup-upi" href="%s" data-qr="%ssupport/#qr" data-track="support-upi">मुझे चाय पिलाएं</a>' % (html.escape(upi_link()), r)) if SUP_UPI else ''
        return ('<aside class="support sup-after" data-support-after hidden aria-label="DocAura को सपोर्ट करें">'
                '<div class="sup-scene">' + CHAI_SCENE + '</div><div class="sup-text"><b>क्या DocAura ने आपका काम आसान किया?</b>'
                '<span>यह सबके लिए फ़्री है, और आप जैसे अच्छे लोगों की वजह से फ़्री रहता है। चाहें तो मुझे एक चाय पिलाएं — जितनी आपकी मर्ज़ी, कोई दबाव नहीं। 💜</span></div>'
                '<div class="sup-btns">%s<a class="sup-more" href="%ssupport/">और तरीके</a></div></aside>') % (btn, r)
    upi_btn = ('<a class="btn sup-upi" href="%s" data-qr="%ssupport/#qr" data-track="support-upi">Buy me a chai</a>' % (html.escape(upi_link()), r)) if SUP_UPI else ''
    bmc_btn = ('<a class="btn %s sup-abroad" href="%s" target="_blank" rel="noopener noreferrer" data-track="support-abroad">🌍 Tip $1–$5 from abroad</a>' % (
        'btn-light' if SUP_UPI else '', ABROAD_URL)) if ABROAD_URL else ''
    if kind == 'after':
        return ('<aside class="support sup-after" data-support-after hidden aria-label="Support DocAura">'
                '<div class="sup-scene">' + CHAI_SCENE + '</div><div class="sup-text"><b>Did DocAura save your day?</b>'
                '<span>It’s free for everyone, and it stays that way because of kind people like you. If you wish, buy me a chai — any amount, no pressure. 💜</span></div>'
                '<div class="sup-btns">%s%s<a class="sup-more" href="%ssupport/">More ways</a></div></aside>') % (upi_btn, bmc_btn, r)
    if kind == 'home':
        return ('<section class="section"><div class="wrap"><aside class="support sup-home" aria-label="Support DocAura">'
                '<div class="sup-cup">' + CHAI_SVG + '</div><div class="sup-text"><b>Made with love, kept free by kindness</b>'
                '<span>No login, no watermark, no subscription — ever. If DocAura helped you, you can buy me a chai. Totally your wish. 💜</span></div>'
                '<div class="sup-btns"><a class="btn" href="%ssupport/" data-track="support-home">Support DocAura</a></div></aside></div></section>') % r
    qr = ('<figure class="sup-qr" id="qr"><span class="sup-qr-tag">🇮🇳 In India · UPI</span><img src="%sassets/img/upi-qr.svg" width="220" height="220" alt="UPI QR code to support DocAura">'
          '<figcaption>Scan with GPay, PhonePe, Paytm or any UPI app. Type <b>any amount you wish</b>.</figcaption></figure>') % r if SUP_UPI else ''
    if ABROAD_URL:
        qr += ('<figure class="sup-qr"><span class="sup-qr-tag">🌍 Abroad · card or PayPal</span><img src="%sassets/img/abroad-qr.svg" width="220" height="220" alt="QR code to tip DocAura from abroad">'
               '<figcaption>Scan to tip on %s. <b>$1 to $5</b> is plenty. Thank you!</figcaption></figure>') % (r, ABROAD_NAME)
    if qr: qr = '<div class="sup-qrs">' + qr + '</div>'
    return ('<div class="support sup-full"><div class="sup-scene big">' + CHAI_SCENE + '</div>'
            '<div class="sup-btns center">%s%s</div>%s'
            '<p class="hint" style="text-align:center;margin:0">Payments go straight to my %s. DocAura never sees your card or bank details.</p></div>') % (upi_btn, bmc_btn, qr,
            ('UPI / %s account' % ABROAD_NAME) if (SUP_UPI and ABROAD_URL) else ('UPI account' if SUP_UPI else ABROAD_NAME + ' account'))

def og_image(meta):
    """Per-tool social preview picture (made by build/og_images.py); falls back to the general one."""
    for k in (meta.get('family'), meta['slug'].replace('hi/', '')):
        if k and os.path.exists(os.path.join(ROOT, 'assets', 'img', 'og', k + '.png')): return 'og/%s.png' % k
    return 'share.png'

def csp():
    """Content-Security-Policy: only our own scripts run, and pages cannot send data to other websites.
    Ad domains are allowed only once an AdSense id is set in config.json."""
    ads_script = ' https://pagead2.googlesyndication.com https://*.googlesyndication.com https://*.google.com https://*.doubleclick.net https://*.googleadservices.com https://*.adtrafficquality.google https://fundingchoicesmessages.google.com' if ADS_ON else ''
    ads_frame = 'https://*.doubleclick.net https://*.googlesyndication.com https://*.google.com https://*.adtrafficquality.google' if ADS_ON else "'none'"
    ads_conn = ' https://*.google.com https://*.googlesyndication.com https://*.doubleclick.net https://*.adtrafficquality.google https://*.googleadservices.com' if ADS_ON else ''
    ads_img = ' https:' if ADS_ON else ''
    if CF_TOKEN:
        ads_script += ' https://static.cloudflareinsights.com'; ads_conn += ' https://cloudflareinsights.com'
    if UMAMI_ID:
        ads_script += ' https://cloud.umami.is'; ads_conn += ' https://cloud.umami.is https://api-gateway.umami.dev'
    if STATS_URL:
        ads_conn += ' ' + STATS_URL
    g_frame = ''
    if GOOGLE_ID:
        ads_script += ' https://accounts.google.com/gsi/client'; ads_conn += ' https://accounts.google.com/gsi/'; g_frame = ' https://accounts.google.com/gsi/'
    return ("default-src 'self'; "
            "script-src 'self' 'wasm-unsafe-eval' 'inline-speculation-rules'%s; " % ads_script +
            "style-src 'self' 'unsafe-inline'%s; " % (' https://accounts.google.com/gsi/style' if GOOGLE_ID else '') +
            "font-src 'self' data:; "
            "img-src 'self' data: blob:%s; " % ads_img +
            "connect-src 'self' blob: data:%s; " % ads_conn +
            "worker-src 'self' blob:; child-src 'self' blob:; "
            "frame-src %s; " % ((ads_frame if ads_frame != "'none'" else '') + g_frame if (ADS_ON or GOOGLE_ID) else "'none'").strip() +
            "object-src 'none'; base-uri 'self'; form-action 'self'; upgrade-insecure-requests")

def email_html():
    u, d = CONFIG['contact_email'].split('@')
    # Built into a real link by common.js, so simple spam bots can't read the address from the page source
    return '<a class="js-email" href="%scontact/" data-u="%s" data-d="%s">%s [at] %s</a>' % ('{{R}}', html.escape(u), html.escape(d), html.escape(u), html.escape(d.replace('.', ' [dot] ')))

def write_site_config():
    js = '/* Generated by build/build.py from build/config.json - do not edit by hand */\nwindow.SK_CONFIG = %s;\n' % json.dumps({
        'adsenseClient': CONFIG.get('adsense_client', ''), 'umamiId': UMAMI_ID, 'statsUrl': STATS_URL, 'brand': BRAND['name'], 'upi': CONFIG.get('support_upi', ''), 'resumePlans': [[10, 2], [50, 10]], 'googleClientId': GOOGLE_ID})
    # Apply the remembered "Bigger text" choice before the page paints (common.js loads deferred)
    js += "try{if(localStorage.getItem('sk-big')==='1')document.documentElement.classList.add('big-text')}catch(e){}\n"
    open(os.path.join(ROOT, 'assets', 'js', 'site-config.js'), 'w').write(js)

import hashlib
def ver(rel_path):
    try: return hashlib.md5(open(os.path.join(ROOT, rel_path), 'rb').read()).hexdigest()[:8]
    except OSError: return '0'

SPEC_RULES = ('\n<script type="speculationrules">{"prerender":[{"where":{"and":[{"href_matches":"/*"},'
              '{"not":{"href_matches":"*.pdf"}},{"not":{"selector_matches":"[download],[target=_blank],[data-no-prerender]"}}]},'
              '"eagerness":"moderate"}]}</script>')

def page(meta, body):
    slug = meta['slug']
    depth = 0 if slug in ('', '404') else slug.count('/') + 1
    r = rel(depth)
    if slug == '404':
        r = '/' + CONFIG.get('base_path', '').strip('/') + '/' if CONFIG.get('base_path') else '/'
        r = r.replace('//', '/')
    url = SITE_URL + '/' + (slug + '/' if slug and slug != '404' else '')
    if meta.get('tool'):
        body = tool_shell(meta, body, r)
    if meta.get('article'):
        body = article_shell(meta, body, r)
    body = re.sub(r'\{\{TOPIC_GUIDES:(\w+)\}\}', lambda m: '<div class="guide-grid">' + ''.join('<a class="guide-card" href="%s%s/"><span class="g-tag">Guide</span><b>%s</b><span>%s</span></a>' % (r, g['slug'], html.escape(g['h1']), html.escape(g['desc'])) for g in GUIDES if g.get('topic') == m.group(1)) + '</div>', body)
    body = body.replace('{{VIDEO}}', video_html(slug)).replace('{{GUIDE_CARDS}}', guide_cards(r, 3)).replace('{{ALL_GUIDES}}', guide_cards(r))
    body = body.replace('{{EMAIL}}', email_html()).replace('{{R}}', r).replace('{{TOOL_GRID}}', tool_grid(r)).replace('{{BRAND}}', BRAND['name']).replace('{{EMAIL}}', email_html()).replace('{{ANALYTICS_NOTE}}', ANALYTICS_NOTE).replace('{{SUPPORT_AFTER}}', support_html(r, 'after')).replace('{{SUPPORT_HOME}}', support_html(r, 'home')).replace('{{SUPPORT_FULL}}', support_html(r, 'full')).replace('{{UPDATED}}', CONFIG.get('policy_updated', '19 October 2026'))
    body = re.sub(r'\{\{ICON:(\w+):(\d+):([#\w]+)\}\}', lambda m: icon(m.group(1), int(m.group(2)), m.group(3)), body)
    from seo_titles import TITLES, short_desc
    base_t = TITLES.get(slug, meta['title'])
    sfx = ' | ' + BRAND['name']
    title = base_t if BRAND['name'] in base_t or len(base_t + sfx) > 60 else base_t + sfx
    meta = dict(meta, desc=short_desc(meta['desc']))
    canonical = '<link rel="canonical" href="%s">' % url if SITE_URL and slug != '404' else ''
    og = ''
    if SITE_URL:
        og = ('<meta property="og:title" content="%s"><meta property="og:description" content="%s">'
              '<meta property="og:url" content="%s"><meta property="og:type" content="website">'
              '<meta property="og:image" content="%s/assets/img/%s"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
              '<meta name="twitter:card" content="summary_large_image">') % (html.escape(title), html.escape(meta['desc']), url, SITE_URL, og_image(meta))
    scripts = ''.join('<script src="%s%s?v=%s" defer></script>' % (r, s, ver(s)) for s in meta.get('scripts', []))
    lang = meta.get('lang', 'en')
    # Language versions: tell Google which page is the Hindi / English twin, and offer a switch
    if lang == 'hi':
        alt_slug = meta.get('alt_en', ''); en_slug, hi_slug = alt_slug, slug
    else:
        alt_slug = HI_ALT.get(slug); en_slug, hi_slug = slug, alt_slug
    alt_link = None if alt_slug is None else (alt_slug + '/' if alt_slug else '')
    hreflang = ''
    if alt_slug is not None and SITE_URL and not {en_slug, hi_slug} & NOINDEX:
        u = lambda sl: SITE_URL + '/' + (sl + '/' if sl else '')
        hreflang = ('<link rel="alternate" hreflang="en" href="%s"><link rel="alternate" hreflang="hi" href="%s">'
                    '<link rel="alternate" hreflang="x-default" href="%s">') % (u(en_slug), u(hi_slug), u(en_slug))
    robots = '<meta name="robots" content="noindex">' if slug == '404' else '<meta name="robots" content="noindex, follow">' if slug in NOINDEX else ''
    return '''<!doctype html>
<html lang="%(lang)s">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="%(csp)s">
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s</title>
<meta name="description" content="%(desc)s">
%(canonical)s%(hreflang)s%(og)s%(robots)s
<meta name="theme-color" content="#3B2D8F">%(adsmeta)s
<link rel="icon" href="%(r)sfavicon.ico" sizes="48x48"><link rel="icon" href="%(r)sassets/img/favicon-96.png" sizes="96x96" type="image/png"><link rel="icon" href="%(r)sassets/img/favicon-192.png" sizes="192x192" type="image/png"><link rel="icon" href="%(r)sassets/img/favicon.svg" type="image/svg+xml">
<link rel="manifest" href="%(r)smanifest.webmanifest">
<link rel="apple-touch-icon" href="%(r)sassets/img/icon-192.png">
<link rel="preload" href="%(r)sassets/fonts/poppins-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="%(r)sassets/fonts/poppins-latin-700-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="%(r)sassets/css/style.css?v=%(vcss)s">
<script src="%(r)sassets/js/site-config.js?v=%(vcfg)s"></script>
<script src="%(r)sassets/js/common.js?v=%(vjs)s" data-root="%(r)s" defer></script>%(spec)s%(umami)s
%(schema)s
</head>
<body>
%(header)s
%(body)s
%(footer)s
%(scripts)s%(analytics)s
</body>
</html>
''' % dict(csp=csp(), title=html.escape(title), desc=html.escape(meta['desc']), canonical=canonical, og=og, robots=robots, r=r,
           spec=SPEC_RULES, schema=home_schema(meta) + faq_schema(meta.get('faq')) + tool_schema(meta, url) + article_schema(meta, url) + crumb_schema(meta), header=header(r, meta.get('active'), lang, alt_link),
           body=body, footer=footer(r, lang), scripts=scripts, lang=lang, hreflang=hreflang, vcss=ver('assets/css/style.css'), adsmeta=('\n<meta name="google-adsense-account" content="%s">' % html.escape(CONFIG['adsense_client'])) if ADS_ON else '', vjs=ver('assets/js/common.js'), vcfg=ver('assets/js/site-config.js'),
           umami=('\n<script defer src="https://cloud.umami.is/script.js" data-website-id="%s" data-domains="%s"></script>' % (UMAMI_ID, re.sub(r'^https?://', '', SITE_URL).split('/')[0])) if UMAMI_ID and slug != '404' else '',
           analytics=('<script defer src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon=\'{"token": "%s"}\'></script>' % CF_TOKEN) if CF_TOKEN and slug != '404' else '')

def parse(path):
    src = open(path, encoding='utf-8').read()
    m = re.match(r'\s*<!---(.*?)--->(.*)', src, re.S)
    meta = json.loads(m.group(1))
    body = m.group(2)
    # optional sections split by <!--howto--> marker
    if '<!--howto-->' in body:
        body, how = body.split('<!--howto-->', 1)
        meta['howto_html'] = how
    return meta, body

def main():
    write_site_config()
    pages_dir = os.path.join(HERE, 'pages')
    urls = []
    files = []
    for root, _, names in os.walk(pages_dir):
        for fn in names:
            if fn.endswith('.html'): files.append(os.path.join(root, fn))
    parsed = [parse(f) for f in sorted(files)]
    parsed += size_variants(parsed)
    parsed += tool_variants(parsed)
    parsed += seo_pages.build_pages()
    parsed += hindi_pages(parsed)
    GUIDES[:] = sorted([m for m, b in parsed if m.get('article')], key=lambda m: m.get('order', 99))
    write_upi_qr()
    if ADS_ON:  # tells ad buyers that only Google may sell ads on this site
        open(os.path.join(ROOT, 'ads.txt'), 'w').write('google.com, %s, DIRECT, f08c47fec0942fa0\n' % CONFIG['adsense_client'].replace('ca-', ''))
    if not SUPPORT_ON:
        parsed = [(m, b) for m, b in parsed if m['slug'] != 'support']
    for meta, body in parsed:
        slug = meta['slug']
        out = os.path.join(ROOT, '404.html') if slug == '404' else os.path.join(ROOT, slug, 'index.html') if slug else os.path.join(ROOT, 'index.html')
        os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, 'w', encoding='utf-8').write(page(meta, body))
        if slug != '404' and slug not in NOINDEX:
            urls.append((SITE_URL + '/' + (slug + '/' if slug else ''), meta.get('priority', '0.8')))
        print('built', os.path.relpath(out, ROOT))
    today = datetime.date.today().isoformat()
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u, p in urls:
        sm.append('  <url><loc>%s</loc><lastmod>%s</lastmod><priority>%s</priority></url>' % (u, today, p))
    sm.append('</urlset>')
    open(os.path.join(ROOT, 'sitemap.xml'), 'w').write('\n'.join(sm) + '\n')
    if CONFIG.get('indexnow_key'):  # IndexNow: proves we own the site so Bing & co. accept instant 'page changed' pings
        k = CONFIG['indexnow_key']; open(os.path.join(ROOT, k + '.txt'), 'w').write(k)
    os.makedirs(os.path.join(ROOT, '.well-known'), exist_ok=True)  # security.txt: where to report security problems (a trust signal)
    open(os.path.join(ROOT, '.well-known', 'security.txt'), 'w').write('Contact: mailto:%s\nExpires: %d-12-31T23:59:59Z\nPreferred-Languages: en, hi\nCanonical: %s/.well-known/security.txt\nPolicy: %s/privacy/\n' % (CONFIG['contact_email'], datetime.date.today().year + 1, SITE_URL, SITE_URL))
    # Digital Asset Links: lets the Android app (online.docaura.app) open docaura.online full-screen, without a browser bar
    open(os.path.join(ROOT, '.well-known', 'assetlinks.json'), 'w').write('[{\n  "relation": ["delegate_permission/common.handle_all_urls"],\n  "target": {\n    "namespace": "android_app",\n    "package_name": "online.docaura.app",\n    "sha256_cert_fingerprints": ["6B:23:17:EE:3D:62:29:5C:EF:7D:3F:70:04:A8:7E:34:55:2D:2A:12:A7:98:6E:E2:9A:B2:37:80:8F:6C:18:43"]\n  }\n}]\n')
    open(os.path.join(ROOT, 'robots.txt'), 'w').write('User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n' % SITE_URL)
    print('built sitemap.xml, robots.txt')

if __name__ == '__main__':
    main()
