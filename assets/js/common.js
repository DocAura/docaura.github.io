/* DocAura shared helpers. Everything runs in the browser — no uploads. */
(function () {
  'use strict';

  // Settings come from build/config.json (via assets/js/site-config.js)
  var CFG = window.SK_CONFIG || {};
  var ADSENSE_CLIENT = CFG.adsenseClient || '';

  // ---- Security: refuse to run inside another site's frame (stops "clickjacking") ----
  var framed = false;
  try { framed = window.top !== window.self; } catch (e) { framed = true; }
  if (framed) {
    // Hide every button so nobody can be tricked into clicking them, and offer a safe link instead
    document.documentElement.classList.add('sk-framed');
    var st = document.createElement('style');
    st.textContent = 'html.sk-framed body > *:not(.sk-frame-msg){display:none!important}.sk-frame-msg{font:600 20px/1.5 system-ui,sans-serif;padding:40px 20px;text-align:center;color:#221A5C}.sk-frame-msg a{color:#3B2D8F}';
    document.head.appendChild(st);
    document.addEventListener('DOMContentLoaded', function () {
      var m = document.createElement('div'); m.className = 'sk-frame-msg';
      var a = document.createElement('a'); a.href = location.href; a.target = '_blank'; a.rel = 'noopener'; a.textContent = 'Open DocAura safely in a new tab';
      m.appendChild(document.createTextNode('For your safety, DocAura does not work inside other websites. ')); m.appendChild(a);
      document.body.appendChild(m);
    });
  }

  var ROOT = (document.currentScript && document.currentScript.getAttribute('data-root')) || './';

  // ---- App mode: inside the installed Android app (TWA) or home-screen app ----
  var APP = (function () {
    var flag = null;
    try { if (/[?&]source=app\b/.test(location.search)) sessionStorage.setItem('docaura-app', '1'); flag = sessionStorage.getItem('docaura-app'); } catch (e) {}
    return window.DOCAURA_NATIVE || flag === '1' || (window.matchMedia && matchMedia('(display-mode: standalone)').matches) || document.referrer.indexOf('android-app://') === 0;
  })();
  if (APP) document.documentElement.classList.add('app-mode');

  document.addEventListener('DOMContentLoaded', function () {
    // Remember tools people use, so the app home can show "Recent"
    var head = document.querySelector('.tool-head h1'), path = location.pathname.replace(/^.*?docaura\.online/, '');
    var slug = location.pathname.replace(/^\/+|\/+$/g, '');
    if (head && slug && !/^(open|offline|support|about|privacy|terms|contact|guides)/.test(slug)) {
      try {
        var rec = JSON.parse(localStorage.getItem('docaura-recent') || '[]').filter(function (x) { return x.s !== slug; });
        rec.unshift({ s: slug, t: head.textContent.trim().slice(0, 40) });
        localStorage.setItem('docaura-recent', JSON.stringify(rec.slice(0, 6)));
      } catch (e) {}
    }
    if (!APP || window.DOCAURA_NATIVE) return;   // the native app draws its own tab bar
    // Bottom tab bar
    var tabs = [['', '🏠', 'Home'], ['resize-image/', '🖼️', 'Photo'], ['compress-pdf/', '📄', 'PDF'], ['resume-builder/', '📋', 'Resume'], ['open/', '📂', 'Open']];
    var nav = document.createElement('nav'); nav.className = 'app-tabs'; nav.setAttribute('aria-label', 'App');
    tabs.forEach(function (t) {
      var a = document.createElement('a'); a.href = ROOT + t[0];
      var here = t[0] ? location.pathname.indexOf('/' + t[0]) !== -1 : /^\/(hi\/)?$/.test(location.pathname);
      if (here) a.setAttribute('aria-current', 'page');
      a.innerHTML = '<span aria-hidden="true">' + t[1] + '</span><small>' + t[2] + '</small>';
      nav.appendChild(a);
    });
    document.body.appendChild(nav);
    // Recent tools on the app home
    var grid = document.getElementById('tool-grid');
    if (grid) {
      var rec2 = []; try { rec2 = JSON.parse(localStorage.getItem('docaura-recent') || '[]'); } catch (e) {}
      var cards = rec2.map(function (r) { return grid.querySelector('a.tool[href$="' + r.s + '/"]'); }).filter(Boolean).slice(0, 4);
      if (cards.length) {
        var sec = document.createElement('section'); sec.className = 'section app-recent';
        sec.innerHTML = '<div class="wrap"><h2>Recent</h2><div class="tools"></div></div>';
        cards.forEach(function (c) { sec.querySelector('.tools').appendChild(c.cloneNode(true)); });
        var hero = document.querySelector('.hero'); if (hero) hero.parentNode.insertBefore(sec, hero.nextSibling);
      }
    }
  });

  // ---- Android visitors on the website: a small, dismissible "Get the app" banner ----
  document.addEventListener('DOMContentLoaded', function () {
    if (APP || !/Android/i.test(navigator.userAgent) || /\/android-app\/?$/.test(location.pathname)) return;
    try { if (localStorage.getItem('docaura-app-banner') === 'no') return; } catch (e) {}
    var main = document.querySelector('main'); if (!main) return;
    var b = document.createElement('div'); b.className = 'app-banner'; b.setAttribute('role', 'region'); b.setAttribute('aria-label', 'DocAura Android app');
    b.innerHTML = '<img src="' + ROOT + 'assets/img/icon-192.png" alt="" width="40" height="40"><div><b>Get the free DocAura app</b><br><small>Works offline · no ads · files stay on your phone</small></div>' +
      '<a class="get" href="' + ROOT + 'android-app/">Get app</a><button type="button" aria-label="Close">×</button>';
    b.querySelector('button').onclick = function () { b.remove(); try { localStorage.setItem('docaura-app-banner', 'no'); } catch (e) {} };
    b.querySelector('a.get').addEventListener('click', function () { try { SK.track && SK.track('app-banner'); } catch (e) {} });
    main.parentNode.insertBefore(b, main);
  });

  // ---- Files shared to DocAura (Share → DocAura, or "Open with"): hand them to this tool's file picker ----
  if (/[?&]shared=1\b/.test(location.search) && !/\/open\/?$/.test(location.pathname) && window.caches) {
    document.addEventListener('DOMContentLoaded', function () {
      caches.open('docaura-inbox').then(function (c) {
        return c.match('/__inbox/meta').then(function (m) {
          if (!m) return;
          return m.json().then(function (meta) {
            return Promise.all(meta.map(function (x, i) {
              return c.match('/__inbox/' + i).then(function (r) { return r ? r.blob().then(function (b) { return new File([b], x.name, { type: x.type }); }) : null; });
            })).then(function (files) {
              files = files.filter(Boolean);
              var input = document.querySelector('.drop input[type=file], input[type=file]');
              if (!input || !files.length) return;
              var dt = new DataTransfer();
              (input.multiple ? files : files.slice(0, 1)).forEach(function (f) { dt.items.add(f); });
              setTimeout(function () {   // let the tool finish setting up first
                input.files = dt.files;
                input.dispatchEvent(new Event('change', { bubbles: true }));
                caches.delete('docaura-inbox');
                if (window.SK && SK.track) SK.track('shared-file-used');
              }, 400);
            });
          });
        });
      }).catch(function () {});
    });
  }

  // ---- Bigger text toggle (remembered per browser) ----
  function store(k, v) { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return null; } }
  if (store('sk-big') === '1') document.documentElement.classList.add('big-text');
  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-big-text]');
    if (!b) return;
    var on = document.documentElement.classList.toggle('big-text');
    store('sk-big', on ? '1' : '0');
    b.setAttribute('aria-pressed', on ? 'true' : 'false');
  });
  // Forms on our pages never post anywhere
  document.addEventListener('submit', function (e) { if (e.target.closest('.rb-form')) e.preventDefault(); });

  document.addEventListener('DOMContentLoaded', function () {
    // Spam-protected email links
    document.querySelectorAll('a.js-email').forEach(function (a) {
      var addr = a.getAttribute('data-u') + '@' + a.getAttribute('data-d');
      a.href = 'mailto:' + addr; a.textContent = addr;
    });
    var b = document.querySelector('[data-big-text]');
    if (b) b.setAttribute('aria-pressed', document.documentElement.classList.contains('big-text') ? 'true' : 'false');
    initAds();
    // UPI links only open an app on phones; on computers send people to the QR code instead
    var phone = /Android|iPhone|iPad|iPod/i.test(navigator.userAgent);
    if (!phone) document.querySelectorAll('a.sup-upi[data-qr]').forEach(function (a) {
      if (location.pathname.replace(/\/+$/, '').slice(-8) === '/support') { a.href = '#qr'; } else { a.href = a.getAttribute('data-qr'); }
    });
  });

  // ---- Ads: only load when a publisher id is set ----
  function initAds() {
    if (!ADSENSE_CLIENT || APP) return;   // no ads inside the app
    var s = document.createElement('script');
    s.async = true;
    s.src = 'https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=' + ADSENSE_CLIENT;
    s.crossOrigin = 'anonymous';
    document.head.appendChild(s);
    document.querySelectorAll('.ad-slot').forEach(function (slot) {
      slot.innerHTML = '<div class="ad-label">Advertisement</div><ins class="adsbygoogle" style="display:block" data-ad-client="' +
        ADSENSE_CLIENT + '" data-ad-format="auto" data-full-width-responsive="true"></ins>';
      (window.adsbygoogle = window.adsbygoogle || []).push({});
    });
  }

  // ---- Hindi pages: translate the messages tools show while they work ----
  if (document.documentElement.lang === 'hi') {
    var HI = [
      [/^Opening your photo…$/, 'आपकी फ़ोटो खुल रही है…'], [/^Opening your PDF…$/, 'आपकी PDF खुल रही है…'],
      [/^Working on it…$/, 'काम चल रहा है…'],
      [/^Make it (\d+)KB\s*$/, '$1KB बनाएं '],
      [/^Trying setting (\d+) of (\d+) — page (\d+) of (\d+)$/, 'सेटिंग $1/$2 आज़मा रहे हैं — पेज $3/$4'],
      [/^Working — page (\d+) of (\d+)$/, 'काम चल रहा है — पेज $1/$2'],
      [/^New size: (.+?) \(was (.+?)\)(.*)$/, function (m, a, b, rest) {
        return 'नया साइज़: ' + a + ' (पहले ' + b + ')' + rest.replace(/ — (\d+)% smaller/, ' — $1% छोटा').replace(/ · (\d+) pages?/, ' · $1 पेज'); }],
      [/^Please choose a PDF file\.$/, 'कृपया एक PDF फ़ाइल चुनें।'],
      [/^Please choose a photo \(JPG, PNG, WEBP or HEIC\)\.$/, 'कृपया एक फ़ोटो चुनें (JPG, PNG, WEBP या HEIC)।'],
      [/^Could not get this photo under (\d+)KB\. Try a bigger size\.$/, 'यह फ़ोटो $1KB से कम नहीं हो पाई। थोड़ा बड़ा साइज़ चुनें।'],
      [/^This pixel size cannot get under (\d+)KB\. Try smaller pixels or a bigger KB size\.$/, 'इस पिक्सेल साइज़ में फ़ोटो $1KB से कम नहीं हो सकती। छोटे पिक्सेल या बड़ा KB साइज़ चुनें।'],
      [/^Please type a width and height between 10 and 8000 pixels\.$/, 'कृपया 10 से 8000 पिक्सेल के बीच चौड़ाई और ऊंचाई लिखें।'],
      [/^We could only get it down to (.+?)\. Try a bigger size, or split the PDF into fewer pages first\.$/, 'हम इसे सिर्फ़ $1 तक छोटा कर पाए। बड़ा साइज़ चुनें, या पहले PDF के पेज कम करें।'],
      [/^This PDF is already very small — we could not make it smaller without losing quality\.$/, 'यह PDF पहले से बहुत छोटी है — क्वालिटी खराब किए बिना इसे और छोटा नहीं किया जा सकता।'],
      // Age calculator
      [/^(\d+) years?, (\d+) months?, (\d+) days?$/, '$1 साल, $2 महीने, $3 दिन'],
      [/^Total: (.+?) days · (.+?) months · Born on a (\w+) · Next birthday in (\d+) days?$/, function (m, d, mo, wd, nb) {
        var W = { Monday: 'सोमवार', Tuesday: 'मंगलवार', Wednesday: 'बुधवार', Thursday: 'गुरुवार', Friday: 'शुक्रवार', Saturday: 'शनिवार', Sunday: 'रविवार' };
        return 'कुल: ' + d + ' दिन · ' + mo + ' महीने · जन्म का दिन: ' + (W[wd] || wd) + ' · अगला जन्मदिन ' + nb + ' दिन में'; }],
      [/^The “as on” date is before the birth date\.$/, '“उम्र इस तारीख़ पर” वाली तारीख़ जन्म की तारीख़ से पहले है।'],
      [/^✗ Not eligible yet — you are under (\d+) years on this date\.$/, '✗ अभी योग्य नहीं — इस तारीख़ पर आपकी उम्र $1 साल से कम है।'],
      [/^✗ Over the age limit — you have completed (\d+) years on this date(?: \(limit includes (\d+) years relaxation\))?\.$/, function (m, a, r) {
        return '✗ उम्र सीमा से ज़्यादा — इस तारीख़ पर आप ' + a + ' साल पूरे कर चुके हैं' + (r ? ' (सीमा में ' + r + ' साल की छूट शामिल है)' : '') + '।'; }],
      [/^✓ Eligible by age(?: \(limit (\d+) years( with relaxation)?\))?\.$/, function (m, a, r) {
        return '✓ उम्र के हिसाब से योग्य' + (a ? ' (सीमा ' + a + ' साल' + (r ? ', छूट के साथ' : '') + ')' : '') + '।'; }],
      // Signature + photo joiner
      [/^Please choose a photo of your signature\.$/, 'कृपया अपने साइन की फ़ोटो चुनें।'],
      [/^Cleaning your signature…$/, 'आपका साइन साफ़ हो रहा है…'], [/^Working…$/, 'काम चल रहा है…'], [/^Opening…$/, 'खुल रहा है…'],
      [/^Making your image…$/, 'आपकी फ़ोटो बन रही है…'], [/^Done! (.+)$/, 'हो गया! $1'],
      [/^Please choose a picture \(JPG, PNG or HEIC\)\.$/, 'कृपया एक फ़ोटो चुनें (JPG, PNG या HEIC)।'],
      [/^✓ Photo added — tap to change$/, '✓ फ़ोटो जुड़ गई — बदलने के लिए टैप करें'], [/^✓ Signature added — tap to change$/, '✓ साइन जुड़ गया — बदलने के लिए टैप करें'],
      [/^Please type your name\.$/, 'कृपया अपना नाम लिखें।'],
      [/^Could not fit under (\d+)KB\. Please pick a bigger size\.$/, '$1KB से कम नहीं हो पाया। कृपया बड़ा साइज़ चुनें।'],
      [/^This pixel size cannot fit under (\d+)KB\. Try “Keep shape” or a bigger KB size\.$/, 'इस पिक्सेल साइज़ में $1KB से कम नहीं हो सकता। “शेप वैसा ही रखें” या बड़ा KB साइज़ चुनें।'],
      [/^Please type a width of 20–3000 and a height of 10–3000 pixels\.$/, 'कृपया चौड़ाई 20–3000 और ऊंचाई 10–3000 पिक्सेल के बीच लिखें।'],
      // Typing test
      [/^Net speed$/, 'नेट स्पीड'], [/^Gross speed$/, 'ग्रॉस स्पीड'], [/^Accuracy$/, 'शुद्धता'], [/^Mistakes$/, 'गलतियां'], [/^Words typed$/, 'टाइप किए शब्द'],
      [/^(\d+) words$/, '$1 शब्द'], [/^(\d+) WPM · (\d+)% accurate$/, '$1 WPM · $2% सही'],
      [/^[✓✗] SSC CHSL target:.*$/, function (t) {
        return t.replace(/SSC CHSL target: (\d+) WPM in Hindi\./, 'SSC CHSL लक्ष्य: हिंदी में $1 WPM।').replace(/SSC CHSL target: (\d+) WPM in English\./, 'SSC CHSL लक्ष्य: अंग्रेज़ी में $1 WPM।')
          .replace('SSC CGL DEST target: 8,000 KDPH.', 'SSC CGL DEST लक्ष्य: 8,000 KDPH।')
          .replace('Tip: slow down a little — accuracy above 95% matters more than raw speed.', 'टिप: थोड़ा धीरे टाइप करें — 95% से ज़्यादा शुद्धता स्पीड से ज़्यादा ज़रूरी है।')
          .replace('Great accuracy! Now practise longer tests (5–10 min).', 'बहुत बढ़िया शुद्धता! अब लंबे टेस्ट (5–10 मिनट) का अभ्यास करें।'); }],
      [/^File name$/, 'फ़ाइल का नाम'],
      [/^Tip: use your name and the assignment, e\.g\. Priya_Maths_Homework3\. Spaces and symbols are removed so upload sites accept it\.$/,
        'टिप: अपना नाम और विषय लिखें, जैसे Priya_Maths_Homework3। स्पेस और चिह्न हटा दिए जाते हैं ताकि वेबसाइट फ़ाइल स्वीकार करे।']
    ];
    var trNode = function (n) {
      var v = n.nodeValue, t = v.trim(); if (!t || /[\u0900-\u097F]/.test(t)) return;
      for (var i = 0; i < HI.length; i++) if (HI[i][0].test(t)) { var out = v.replace(t, t.replace(HI[i][0], HI[i][1])); if (out !== v) n.nodeValue = out; return; }
    };
    var walk = function (root) {
      if (root.nodeType === 3) return trNode(root);
      var w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), n; while ((n = w.nextNode())) trNode(n);
    };
    document.addEventListener('DOMContentLoaded', function () {
      var main = document.getElementById('main') || document.body; walk(main);
      new MutationObserver(function (list) {
        list.forEach(function (m) { if (m.type === 'characterData') trNode(m.target); else m.addedNodes.forEach(walk); });
      }).observe(main, { subtree: true, childList: true, characterData: true });
    });
  }

  // ---- Helpers used by every tool ----
  var SK = {};
  SK.root = ROOT;

  // ---- Usage counting (only when an Umami website id is set in build/config.json) ----
  // Counts what people use: tool, option picked, download, error. Never file names or file contents.
  var PAGE = location.pathname.replace(/^\/+|\/+$/g, '').replace(/\/index\.html$/, '') || 'home';
  var trackQueue = [];
  function sendTracks() {
    if (!(window.umami && window.umami.track)) return false;
    while (trackQueue.length) { var q = trackQueue.shift(); try { window.umami.track(q[0], q[1]); } catch (e) {} }
    return true;
  }
  // Our own private recorder (DocAura Stats on Netlify): same anonymous data, sent as a tiny beacon
  function toStats(name, d) {
    if (!CFG.statsUrl) return;
    var body = JSON.stringify({ n: name, p: location.pathname, d: d || {}, r: name === 'pageview' ? (document.referrer || '') : '' }).slice(0, 2000);
    try {
      if (navigator.sendBeacon && navigator.sendBeacon(CFG.statsUrl + '/api/e', body)) return;
    } catch (e) {}
    try { fetch(CFG.statsUrl + '/api/e', { method: 'POST', body: body, mode: 'no-cors', keepalive: true, headers: { 'content-type': 'text/plain' } }); } catch (e) {}
  }
  if (CFG.statsUrl && !/^\/404/.test(location.pathname) && !document.querySelector('meta[name="robots"][content*="noindex"]')) {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', function () { toStats('pageview'); });
    else toStats('pageview');
  }
  SK.track = function (name, data, statsOnly) {
    var d = { tool: PAGE };
    for (var k in (data || {})) if (Object.prototype.hasOwnProperty.call(data, k)) d[k] = String(data[k]).slice(0, 60);
    toStats(name, d);
    if (!CFG.umamiId || statsOnly) return;
    trackQueue.push([name, d]);
    if (!sendTracks()) {   // tracker still loading: try again shortly
      var tries = 0, iv = setInterval(function () { if (sendTracks() || ++tries > 40) clearInterval(iv); }, 250);
    }
  };
  // Time spent: seconds since the page opened, rounded into simple buckets for the dashboard
  var T0 = Date.now(), usedTool = false, sentLeave = false;
  function secs() { return Math.round((Date.now() - T0) / 1000); }
  function bucket(n) { return n < 10 ? '0-10s' : n < 30 ? '10-30s' : n < 60 ? '30-60s' : n < 180 ? '1-3 min' : n < 600 ? '3-10 min' : '10+ min'; }
  // When someone who actually used a tool leaves the page, record how long they stayed
  function leave() {
    if (!usedTool || sentLeave) return; sentLeave = true;
    var n = secs(); SK.track('time-on-tool', { time: bucket(n), seconds: n });
  }
  document.addEventListener('visibilitychange', function () { if (document.visibilityState === 'hidden') leave(); });
  window.addEventListener('pagehide', leave);
  function ext(name) { var m = /\.([A-Za-z0-9]{1,5})$/.exec(name || ''); return m ? m[1].toLowerCase() : 'other'; }
  // Every tap on a link or tool card: which one, and where it goes (own recorder only, never typed text)
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href]');
    if (!a || a.closest('[data-track]') || a.hasAttribute('data-track')) return;
    var label = a.getAttribute('data-yt') || (a.querySelector('.t, b') || a).textContent.replace(/\s+/g, ' ').trim().slice(0, 40) || a.getAttribute('aria-label') || 'link';
    var href = a.getAttribute('href') || '', to;
    try { var u = new URL(href, location.href); to = u.origin === location.origin ? u.pathname : u.hostname; } catch (er) { to = 'other'; }
    var area = a.closest('.yt-strip') ? 'youtube strip' : a.closest('header') ? 'top menu' : a.closest('footer') ? 'footer' : a.closest('#tool-grid') ? 'tool list' : a.closest('.related, .show-grid, .guide-grid') ? 'suggestions' : 'page';
    SK.track('click', { label: label, to: to, area: area }, true);
  }, true);
  // How far down people scroll and how long they stay, sent once when they leave the page
  var maxScroll = 0, sentPageLeave = false;
  window.addEventListener('scroll', function () {
    var h = document.documentElement.scrollHeight - innerHeight;
    var pct = h > 0 ? Math.round(scrollY / h * 100) : 100; if (pct > maxScroll) maxScroll = pct;
  }, { passive: true });
  function pageLeave() {
    if (sentPageLeave) return; sentPageLeave = true;
    var n = secs(), sc = maxScroll >= 90 ? '100% (bottom)' : maxScroll >= 50 ? '50-90%' : maxScroll >= 25 ? '25-50%' : 'top only';
    SK.track('page-leave', { time: bucket(n), seconds: n, scroll: sc }, true);
  }
  document.addEventListener('visibilitychange', function () { if (document.visibilityState === 'hidden') pageLeave(); });
  window.addEventListener('pagehide', pageLeave);

  // Main action buttons ("Make my PDF smaller", "Use this example"...)
  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('.btn-big, [data-track]');
    var tr = b && b.getAttribute('data-track');
    if (tr && tr.indexOf('support') === 0) {   // "Buy me a chai" taps get their own clear event
      var where = { 'support-grid': 'homepage card', 'support-home': 'homepage card', 'support-upi': 'chai button (UPI)', 'support-bmc': 'coffee button' }[tr] || tr;
      var spot = b.closest('[data-support-after]') ? 'after download' : (/\/support\/?$/.test(location.pathname) ? 'support page' : 'page');
      SK.track('support-click', { button: where, where: tr === 'support-grid' ? 'homepage' : spot });
      return;
    }
    if (b) usedTool = true;
    if (b) SK.track('action', { button: b.getAttribute('data-track') || (b.textContent || '').replace(/\s+/g, ' ').trim() });
  }, true);

  SK.bytes = function (n) {
    if (n < 1024) return n + ' bytes';
    if (n < 1024 * 1024) return (n / 1024).toFixed(n < 10240 ? 1 : 0) + ' KB';
    return (n / 1024 / 1024).toFixed(2) + ' MB';
  };

  SK.baseName = function (name) { return name.replace(/\.[^.]+$/, ''); };

  // Upload portals (Canvas, Moodle, Google Classroom, govt sites) often reject names with # & % ( ) or spaces.
  SK.safeName = function (name, ext) {
    var m = String(name || '').match(/^(.*?)(\.[A-Za-z0-9]{2,5})?$/);
    var base = (m[1] || 'file').normalize('NFKD').replace(/[̀-ͯ]/g, '')
      .replace(/[^A-Za-z0-9._-]+/g, '-').replace(/-+/g, '-').replace(/^[-.]+|[-.]+$/g, '').slice(0, 80) || 'file';
    return base + (ext || m[2] || '');
  };

  SK.download = function (blob, filename) {
    filename = SK.safeName(filename);
    var n = secs(); SK.track('download', { type: ext(filename), time: bucket(n), seconds: n });
    // After a successful download, gently show the optional "buy me a chai" card
    setTimeout(function () {
      document.querySelectorAll('[data-support-after][hidden]').forEach(function (el) { el.hidden = false; SK.track('support-shown'); });
      document.querySelectorAll('[data-share-after][hidden]').forEach(function (el) { el.hidden = false; });
      SK.thanks();
    }, 900);
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url; a.download = filename;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 60000);
  };


  // After a download: a warm thank-you card with our puppy mascot and an optional chai. Once per visit, easy to close.
  SK.thanks = function () {
    try { if (sessionStorage.getItem('docaura-thanks')) return; sessionStorage.setItem('docaura-thanks', '1'); } catch (e) {}
    if (/\/support\/?$/.test(location.pathname) || document.getElementById('thx')) return;
    var hi = (document.documentElement.lang || '').indexOf('hi') === 0;
    var upi = document.querySelector('a.sup-upi'), sup = (document.querySelector('a.sup-more, a.sup-chip') || {}).href || '/support/';
    var mobile = /Android|iPhone|iPad/i.test(navigator.userAgent);
    var tz = ''; try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch (e) {}
    var abroad = !/^Asia\/(Kolkata|Calcutta)$/.test(tz), ab = document.querySelector('a.sup-abroad');
    var href = (abroad && ab) ? ab.getAttribute('href') : (upi && mobile) ? upi.getAttribute('href') : sup;
    var t = hi ? {
      h: 'आपकी फ़ाइल तैयार है! 🎉',
      p: 'DocAura को एक इंसान ने भारत में बनाया है, ताकि हर स्टूडेंट और नौकरी ढूँढने वाले को ये टूल्स फ़्री मिलें। कोई वॉटरमार्क नहीं, कोई लॉगिन नहीं। अगर आज इसने आपकी मदद की, तो ₹10 की एक छोटी-सी चाय अगले इंसान के लिए इसे फ़्री रखती है।',
      b: 'मुझे एक चाय पिलाएं ☕', l: 'अभी नहीं', s: 'पपी भी आपको थैंक यू कहता है 🐶'
    } : {
      h: 'Your file is ready! 🎉',
      p: 'DocAura is made by one person in India so every student and job seeker gets these tools free, with no watermark and no login. If it saved your day, a small ' + ((abroad && ab) ? 'tip (even $1)' : 'chai (even ₹10)') + ' keeps it free for the next person.',
      b: (abroad && ab) ? 'Tip $1 to $5 ☕' : 'Buy me a chai ☕', l: 'Maybe later', s: 'Our little pup says thank you too 🐶'
    };
    var pup = '<svg class="thx-pup" viewBox="0 0 160 140" aria-hidden="true">' +
      '<ellipse cx="80" cy="132" rx="52" ry="6" fill="#3B2D8F" opacity=".12"/>' +
      '<g class="thx-tail"><path d="M118 96 q22 -6 20 -30" fill="none" stroke="#C8702A" stroke-width="9" stroke-linecap="round"/></g>' +
      '<ellipse cx="80" cy="100" rx="40" ry="30" fill="#E9A35C"/>' +
      '<g class="thx-head"><path d="M42 40 q-14 26 6 44 l10 -30z" fill="#9A5420"/><path d="M118 40 q14 26 -6 44 l-10 -30z" fill="#9A5420"/>' +
      '<circle cx="80" cy="56" r="34" fill="#F2B56E"/><ellipse cx="80" cy="70" rx="18" ry="13" fill="#FFE3C2"/>' +
      '<g class="thx-eyes"><circle cx="67" cy="52" r="5" fill="#221A5C"/><circle cx="93" cy="52" r="5" fill="#221A5C"/><circle cx="68.5" cy="50.5" r="1.6" fill="#fff"/><circle cx="94.5" cy="50.5" r="1.6" fill="#fff"/></g>' +
      '<ellipse cx="80" cy="64" rx="6" ry="4.5" fill="#221A5C"/><path d="M73 72 q7 6 14 0" fill="none" stroke="#221A5C" stroke-width="2.4" stroke-linecap="round"/>' +
      '<ellipse cx="62" cy="66" rx="5" ry="3" fill="#F08DAE" opacity=".7"/><ellipse cx="98" cy="66" rx="5" ry="3" fill="#F08DAE" opacity=".7"/></g>' +
      '<g class="thx-cup"><rect x="66" y="96" width="28" height="24" rx="5" fill="#fff" stroke="#3B2D8F" stroke-width="2.5"/><rect x="69" y="100" width="22" height="9" rx="2" fill="#C8702A"/>' +
      '<path d="M94 102 q9 0 9 7 t-9 7" fill="none" stroke="#3B2D8F" stroke-width="2.5"/>' +
      '<path class="thx-steam" d="M74 90 q-4 -6 0 -12 M86 90 q-4 -6 0 -12" fill="none" stroke="#C9BEEA" stroke-width="3" stroke-linecap="round"/></g>' +
      '<g class="thx-hearts"><path d="M128 30 c0 -6 8 -6 8 0 c0 -6 8 -6 8 0 c0 6 -8 10 -8 12 c0 -2 -8 -6 -8 -12z" fill="#F08DAE"/>' +
      '<path d="M20 44 c0 -5 6 -5 6 0 c0 -5 6 -5 6 0 c0 5 -6 8 -6 10 c0 -2 -6 -5 -6 -10z" fill="#C9BEEA"/></g></svg>';
    var el = document.createElement('div');
    el.id = 'thx'; el.className = 'thx'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-modal', 'false'); el.setAttribute('aria-labelledby', 'thx-h');
    el.innerHTML = '<div class="thx-card"><button type="button" class="thx-x" aria-label="Close">×</button>' + pup +
      '<h2 id="thx-h">' + t.h + '</h2><p>' + t.p + '</p>' +
      '<div class="thx-btns"><a class="btn thx-go" href="' + href + '"' + ((abroad && ab) ? ' target="_blank" rel="noopener noreferrer"' : '') + ' data-track="support-thanks">' + t.b + '</a>' +
      '<button type="button" class="thx-later">' + t.l + '</button></div><small>' + t.s + '</small></div>';
    document.body.appendChild(el);
    requestAnimationFrame(function () { el.classList.add('in'); });
    function close() { el.classList.remove('in'); setTimeout(function () { el.remove(); }, 400); document.removeEventListener('keydown', esc); }
    function esc(e) { if (e.key === 'Escape') close(); }
    el.querySelector('.thx-x').addEventListener('click', close);
    el.querySelector('.thx-later').addEventListener('click', close);
    el.addEventListener('click', function (e) { if (e.target === el) close(); });
    document.addEventListener('keydown', esc);
    if (SK.track) SK.track('thanks-shown');
  };


  // Lifetime counters (visits, pages viewed, downloads) from our own anonymous stats service
  (function () {
    var big = document.querySelector('[data-totals]'), mini = document.querySelector('[data-totals-mini]');
    if ((!big && !mini) || !CFG.statsUrl || !window.fetch) return;
    var hi = (document.documentElement.lang || '').indexOf('hi') === 0;
    fetch(CFG.statsUrl + '/api/totals', { credentials: 'omit' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (t) {
      if (!t || !(t.views > 0)) return;
      var fmt = function (n) { return Math.round(n).toLocaleString('en-IN'); };
      if (mini) {
        mini.textContent = hi ? ('अब तक ' + fmt(t.visits) + ' विज़िट · ' + fmt(t.downloads) + ' फ़ाइलें डाउनलोड')
                              : (fmt(t.visits) + ' visits · ' + fmt(t.views) + ' pages viewed · ' + fmt(t.downloads) + ' files downloaded so far');
        mini.hidden = false;
      }
      if (!big) return;
      big.hidden = false;
      var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
      // 3D rolling odometer: each digit is a drum of 0-9 that spins into place
      function odometer(el, end) {
        var str = fmt(end); el.textContent = ''; el.classList.add('odo'); el.setAttribute('aria-label', str);
        var drums = [];
        str.split('').forEach(function (ch, i) {
          if (!/\d/.test(ch)) { var sep = document.createElement('span'); sep.className = 'odo-sep'; sep.textContent = ch; el.appendChild(sep); return; }
          var d = document.createElement('span'); d.className = 'odo-d'; d.setAttribute('aria-hidden', 'true');
          var strip = document.createElement('span'); strip.className = 'odo-strip';
          for (var r = 0; r < 3; r++) for (var n = 0; n < 10; n++) { var c = document.createElement('span'); c.textContent = n; strip.appendChild(c); }
          d.appendChild(strip); el.appendChild(d);
          drums.push({ strip: strip, n: Number(ch), i: drums.length });
        });
        var total = drums.length;
        requestAnimationFrame(function () { requestAnimationFrame(function () {
          drums.forEach(function (x) {
            var spins = 1 + (total - x.i);   // right-hand digits spin more, like a real counter
            x.strip.style.transitionDelay = (x.i * 90) + 'ms';
            x.strip.style.transitionDuration = (1400 + (total - x.i) * 220) + 'ms';
            x.strip.style.transform = 'translateY(' + (-(Math.min(spins, 2) * 10 + x.n) * 1.2) + 'em)';
          });
        }); });
      }
      function run() {
        big.querySelectorAll('b[data-k]').forEach(function (el) {
          var end = Number(t[el.getAttribute('data-k')]) || 0;
          if (reduce) { el.textContent = fmt(end); return; }
          odometer(el, end);
        });
        big.classList.add('rolled');
      }
      if ('IntersectionObserver' in window && !reduce) {
        var io = new IntersectionObserver(function (es) { if (es[0].isIntersecting) { io.disconnect(); run(); } }, { threshold: .4 });
        io.observe(big);
      } else run();
      // gentle 3D tilt that follows the finger / mouse
      if (!reduce) big.querySelectorAll('.tot').forEach(function (card) {
        card.addEventListener('pointermove', function (e) {
          var r = card.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - .5, y = (e.clientY - r.top) / r.height - .5;
          card.style.transform = 'perspective(600px) rotateY(' + (x * 14) + 'deg) rotateX(' + (-y * 14) + 'deg) translateZ(6px)';
        });
        card.addEventListener('pointerleave', function () { card.style.transform = ''; });
      });
    }).catch(function () {});
  })();


  // Gentle reveal as sections scroll into view (skipped for reduced motion or old browsers)
  (function () {
    var els = document.querySelectorAll('.reveal, main .section > .wrap > h2, .tools .tool, .guide-card, .sup-home');
    if (!('IntersectionObserver' in window) || (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches)) {
      els.forEach(function (e) { e.classList.add('in'); }); return;
    }
    var io = new IntersectionObserver(function (list) {
      list.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add('in'); io.unobserve(en.target); } });
    }, { rootMargin: '0px 0px -8% 0px' });
    els.forEach(function (e, i) {
      var r = e.getBoundingClientRect();
      if (r.top < innerHeight) { e.classList.add('in'); return; }   // already on screen: show at once, no flash
      if (!e.classList.contains('reveal')) { e.classList.add('reveal'); e.style.transitionDelay = (i % 4) * 40 + 'ms'; }
      io.observe(e);
    });
  })();

  // Drop zone: el = .drop element containing <input type=file>
  SK.drop = function (el, onFiles) {
    var input = el.querySelector('input[type=file]');
    function guard(files) {
      var big = files.filter(function (f) { return f.size > 300 * 1024 * 1024; });
      if (big.length && !window.confirm('“' + big[0].name + '” is very large (' + SK.bytes(big[0].size) + '). It may be slow or fail on a phone. Continue?')) return;
      usedTool = true; SK.track('file-chosen', { files: files.length, type: ext(files[0] && files[0].name) });
      onFiles(files);
    }
    input.addEventListener('change', function () {
      if (input.files.length) guard(Array.prototype.slice.call(input.files));
      input.value = '';
    });
    ['dragenter', 'dragover'].forEach(function (t) {
      el.addEventListener(t, function (e) { e.preventDefault(); el.classList.add('over'); });
    });
    ['dragleave', 'drop'].forEach(function (t) {
      el.addEventListener(t, function (e) { e.preventDefault(); el.classList.remove('over'); });
    });
    el.addEventListener('drop', function (e) {
      var f = Array.prototype.slice.call(e.dataTransfer.files || []);
      if (f.length) guard(f);
    });
  };

  // Status box: SK.status(el, 'info'|'ok'|'err', text, percent?)
  SK.status = function (el, kind, text, pct) {
    if (!kind) { el.className = 'status'; el.innerHTML = ''; return; }
    el.className = 'status show ' + kind;
    if (kind === 'err') SK.track('error', { message: String(text || '').replace(/“[^”]*”|"[^"]*"/g, '…') });
    el.setAttribute('role', kind === 'err' ? 'alert' : 'status');
    el.textContent = text;
    if (typeof pct === 'number') {
      var w = document.createElement('div'); w.className = 'bar-wrap';
      var f = document.createElement('div'); f.className = 'bar-fill'; f.style.width = Math.round(pct) + '%';
      w.appendChild(f); el.appendChild(w);
    }
  };

  // Choice buttons (aria-pressed group). Returns getter.
  // Run fn after the screen WIDTH changes. Phone keyboards only change the height, and redrawing
  // then would remove the box being typed in and close the keyboard.
  SK.onWidthChange = function (fn, delay) {
    var w = window.innerWidth, t;
    window.addEventListener('resize', function () {
      if (Math.abs(window.innerWidth - w) < 2) return;
      w = window.innerWidth; clearTimeout(t); t = setTimeout(fn, delay || 200);
    });
  };

  SK.choices = function (container, onChange) {
    var btns = container.querySelectorAll('.choice');
    btns.forEach(function (b) {
      b.addEventListener('click', function () {
        btns.forEach(function (x) { x.setAttribute('aria-pressed', 'false'); });
        b.setAttribute('aria-pressed', 'true');
        SK.track('option', { group: container.id || 'choice', value: b.getAttribute('data-value') });
        if (onChange) onChange(b.getAttribute('data-value'));
      });
    });
    return function () {
      var on = container.querySelector('.choice[aria-pressed="true"]');
      return on ? on.getAttribute('data-value') : null;
    };
  };

  SK.isPdf = function (f) { return f.type === 'application/pdf' || /\.pdf$/i.test(f.name); };
  SK.isImage = function (f) { return /^image\//.test(f.type) || /\.(jpe?g|png|webp|gif|bmp|heic|heif)$/i.test(f.name); };
  SK.isHeic = function (f) { return /heic|heif/i.test(f.type) || /\.(heic|heif)$/i.test(f.name); };

  SK.readBuffer = function (file) { return file.arrayBuffer(); };

  SK.loadImage = function (src) {
    return new Promise(function (res, rej) {
      var img = new Image();
      img.onload = function () { res(img); };
      img.onerror = function () { rej(new Error('Could not open this picture.')); };
      img.src = src;
    });
  };

  // Opens any image file (including iPhone HEIC) as an <img>.
  SK.fileToImage = function (file) {
    var p = SK.isHeic(file) ? SK.heicToJpeg(file, 0.95) : Promise.resolve(file);
    return p.then(function (blob) {
      var url = URL.createObjectURL(blob);
      return SK.loadImage(url);
    });
  };

  // iPhone HEIC/HEIF → JPEG blob. Safari can open HEIC itself; other browsers use the libheif decoder (WebAssembly).
  var heifLib = null;
  SK.heicToJpeg = function (file, quality) {
    var url = URL.createObjectURL(file);
    return SK.loadImage(url).then(function (img) { // native support (Safari)
      var c = document.createElement('canvas'); c.width = img.naturalWidth; c.height = img.naturalHeight;
      c.getContext('2d').drawImage(img, 0, 0); URL.revokeObjectURL(url);
      return SK.canvasToBlob(c, 'image/jpeg', quality || 0.92);
    }, function () {
      URL.revokeObjectURL(url);
      if (!heifLib) heifLib = SK.loadScript(ROOT + 'assets/vendor/libheif-bundle.js').then(function () {
        var lib = window.libheif; return typeof lib === 'function' ? lib() : lib;
      });
      return Promise.all([heifLib, file.arrayBuffer()]).then(function (r) {
        var dec = new r[0].HeifDecoder(), imgs = dec.decode(new Uint8Array(r[1]));
        if (!imgs || !imgs.length) throw new Error('This photo could not be opened.');
        var im = imgs[0], w = im.get_width(), h = im.get_height();
        var c = document.createElement('canvas'); c.width = w; c.height = h;
        var ctx = c.getContext('2d'), id = ctx.createImageData(w, h);
        return new Promise(function (res, rej) {
          im.display(id, function (out) { if (!out) return rej(new Error('This photo could not be opened.')); ctx.putImageData(id, 0, 0); res(); });
        }).then(function () {
          imgs.forEach(function (x) { if (x.free) x.free(); });
          return SK.canvasToBlob(c, 'image/jpeg', quality || 0.92);
        });
      });
    });
  };

  SK.canvasToBlob = function (canvas, type, q) {
    return new Promise(function (res) { canvas.toBlob(res, type, q); });
  };

  var loaded = {};
  SK.loadScript = function (src) {
    if (loaded[src]) return loaded[src];
    loaded[src] = new Promise(function (res, rej) {
      var s = document.createElement('script');
      s.src = src; s.onload = res;
      s.onerror = function () { delete loaded[src]; rej(new Error('Could not load. Please check your internet and try again.')); };
      document.head.appendChild(s);
    });
    return loaded[src];
  };

  SK.pdfLib = function () {
    return SK.loadScript(ROOT + 'assets/vendor/pdf-lib.min.js').then(function () { return window.PDFLib; });
  };
  SK.jsPDF = function () {
    return SK.loadScript(ROOT + 'assets/vendor/jspdf.umd.min.js').then(function () { return window.jspdf.jsPDF; });
  };
  var pdfjsP;
  SK.pdfjs = function () {
    if (!pdfjsP) {
      var base = new URL(ROOT + 'assets/vendor/', location.href).href;
      pdfjsP = import(base + 'pdf.min.mjs').then(function (m) {
        m.GlobalWorkerOptions.workerSrc = base + 'pdf.worker.min.mjs';
        // Safety: never run code from inside a PDF, never fetch anything from the internet for it
        var safe = Object.assign({}, m);
        safe.getDocument = function (src) {
          src = Object.assign({}, src, { isEvalSupported: false, enableXfa: false, disableAutoFetch: true, disableStream: true });
          return m.getDocument(src);
        };
        return safe;
      });
    }
    return pdfjsP;
  };

  // Friendly error text
  SK.errText = function (e) {
    var m = (e && e.message) || String(e);
    if (/password|encrypt/i.test(m)) return 'This PDF is locked with a password. Please unlock it first and try again.';
    if (/Invalid PDF|No PDF header|bad XRef/i.test(m)) return 'This file does not look like a working PDF. Please try another file.';
    return 'Sorry, something went wrong: ' + m;
  };

  // Highlight progress step n (1-based) in the top step bar
  SK.step = function (n) {
    document.querySelectorAll('.progress-steps .ps').forEach(function (el) {
      el.classList.toggle('on', Number(el.getAttribute('data-step')) <= n);
      el.classList.toggle('cur', Number(el.getAttribute('data-step')) === n);
    });
  };

  SK.fileItem = function (name, size, thumbUrl) {
    var li = document.createElement('li'); li.className = 'file-item';
    var t = thumbUrl ? document.createElement('img') : document.createElement('span');
    t.className = 'thumb';
    if (thumbUrl) { t.src = thumbUrl; t.alt = ''; } else { t.innerHTML = '<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#3B2D8F" stroke-width="2" aria-hidden="true"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/></svg>'; }
    var n = document.createElement('span'); n.className = 'nm'; n.textContent = name;
    var s = document.createElement('span'); s.className = 'sz'; s.textContent = SK.bytes(size);
    n.appendChild(s);
    li.appendChild(t); li.appendChild(n);
    return li;
  };

  // "File name" box placed before the download buttons. Returns a getter for the chosen name.
  SK.nameField = function (beforeEl, ext) {
    var wrap = document.createElement('div');
    var id = 'fname-' + Math.random().toString(36).slice(2, 7);
    wrap.innerHTML = '<label class="field-label" for="' + id + '" style="margin-bottom:6px">File name</label>' +
      '<div style="display:flex;align-items:center;gap:8px"><input class="input" id="' + id + '" style="background:#fff" autocomplete="off"><span style="font-weight:700">' + ext + '</span></div>' +
      '<p class="hint" style="margin-top:6px">Tip: use your name and the assignment, e.g. Priya_Maths_Homework3. Spaces and symbols are removed so upload sites accept it.</p>';
    beforeEl.parentNode.insertBefore(wrap, beforeEl);
    var input = wrap.querySelector('input');
    return {
      set: function (n) { input.value = SK.safeName(SK.baseName(n || 'file')); },
      get: function () { return SK.safeName(input.value || 'file', ext); }
    };
  };

  // Render page 1 of a PDF blob into an <img>, return the page count. Lets people check before submitting.
  SK.pdfPreview = async function (blob, img) {
    var pdfjs = await SK.pdfjs();
    var pdf = await pdfjs.getDocument({ data: await blob.arrayBuffer() }).promise;
    var page = await pdf.getPage(1);
    var vp = page.getViewport({ scale: 1 });
    vp = page.getViewport({ scale: 420 / Math.max(vp.width, vp.height) });
    var c = document.createElement('canvas'); c.width = Math.floor(vp.width); c.height = Math.floor(vp.height);
    var ctx = c.getContext('2d'); ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, c.width, c.height);
    await page.render({ canvasContext: ctx, viewport: vp }).promise;
    img.src = c.toDataURL('image/jpeg', 0.85); img.hidden = false;
    var n = pdf.numPages; pdf.destroy();
    return n;
  };

  // Make phone photos of paper readable: removes shadows and uneven light, whitens the paper.
  // mode: 'clear' (keeps colour) or 'bw' (black ink on white). Works on the canvas in place.
  SK.cleanScan = function (canvas, mode) {
    var w = canvas.width, h = canvas.height, ctx = canvas.getContext('2d', { willReadFrequently: true });
    // Estimate the lighting by shrinking the photo a lot (ink disappears, paper brightness stays)
    var cur = canvas, cw = w, ch = h;
    while (cw > 64 || ch > 64) {
      var nw = Math.max(16, Math.round(cw / 2)), nh = Math.max(16, Math.round(ch / 2));
      var t = document.createElement('canvas'); t.width = nw; t.height = nh;
      var tc = t.getContext('2d'); tc.imageSmoothingQuality = 'high'; tc.drawImage(cur, 0, 0, nw, nh);
      cur = t; cw = nw; ch = nh;
      if (nw === 16 && nh === 16) break;
    }
    var bg = document.createElement('canvas'); bg.width = w; bg.height = h;
    var bc = bg.getContext('2d', { willReadFrequently: true }); bc.imageSmoothingQuality = 'high'; bc.drawImage(cur, 0, 0, w, h);
    var im = ctx.getImageData(0, 0, w, h), d = im.data, b = bc.getImageData(0, 0, w, h).data;
    for (var i = 0; i < d.length; i += 4) {
      var r = Math.min(255, d[i] * 255 / Math.max(b[i], 40)),
          g = Math.min(255, d[i + 1] * 255 / Math.max(b[i + 1], 40)),
          bl = Math.min(255, d[i + 2] * 255 / Math.max(b[i + 2], 40));
      if (mode === 'bw') {
        var l = 0.299 * r + 0.587 * g + 0.114 * bl;
        // Soft threshold keeps smooth edges on handwriting
        l = l > 205 ? 255 : l < 125 ? 0 : (l - 125) * 255 / 80;
        d[i] = d[i + 1] = d[i + 2] = l;
      } else {
        // Darken the ink a little, whiten near-white paper
        d[i] = r > 225 ? 255 : Math.max(0, 255 - (255 - r) * 1.3);
        d[i + 1] = g > 225 ? 255 : Math.max(0, 255 - (255 - g) * 1.3);
        d[i + 2] = bl > 225 ? 255 : Math.max(0, 255 - (255 - bl) * 1.3);
      }
    }
    ctx.putImageData(im, 0, 0);
    return canvas;
  };

  // Draw an image onto a new canvas, rotated by 0/90/180/270 and scaled to fit maxSide
  SK.drawRotated = function (img, rot, maxSide) {
    var w = img.naturalWidth || img.width, h = img.naturalHeight || img.height;
    var s = maxSide && Math.max(w, h) > maxSide ? maxSide / Math.max(w, h) : 1;
    var dw = Math.round(w * s), dh = Math.round(h * s);
    var c = document.createElement('canvas');
    var side = rot % 180 !== 0;
    c.width = side ? dh : dw; c.height = side ? dw : dh;
    var ctx = c.getContext('2d'); ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, c.width, c.height);
    ctx.imageSmoothingQuality = 'high';
    ctx.translate(c.width / 2, c.height / 2); ctx.rotate(rot * Math.PI / 180);
    ctx.drawImage(img, -dw / 2, -dh / 2, dw, dh);
    return c;
  };

  // Reorderable file list with up / down / remove buttons.
  // items: [{file, thumb?, rot?}] ; opts: {rotate: true, extra: function(li, item)} ; returns {items, render}
  SK.fileList = function (ul, onChange, opts) {
    opts = opts || {};
    var api = { items: [] };
    var svg = function (d) { return '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#3B2D8F" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' + d + '"/></svg>'; };
    api.render = function () {
      ul.innerHTML = '';
      api.items.forEach(function (it, i) {
        var li = SK.fileItem((i + 1) + '. ' + it.file.name, it.file.size, it.thumb);
        var mk = function (label, d, dis, fn) {
          var b = document.createElement('button'); b.type = 'button'; b.className = 'icon-btn';
          b.setAttribute('aria-label', label + ' ' + it.file.name); b.innerHTML = svg(d); b.disabled = dis;
          b.addEventListener('click', fn); li.appendChild(b);
        };
        if (opts.rotate) {
          var th = li.querySelector('.thumb'); if (th && it.rot) th.style.transform = 'rotate(' + it.rot + 'deg)';
          mk('Turn', 'M21 12a9 9 0 1 1-3-6.7L21 8M21 3v5h-5', false, function () { it.rot = ((it.rot || 0) + 90) % 360; api.render(); });
        }
        if (opts.extra) opts.extra(li, it);
        mk('Move up', 'm6 15 6-6 6 6', i === 0, function () { api.items.splice(i - 1, 0, api.items.splice(i, 1)[0]); api.render(); });
        mk('Move down', 'm6 9 6 6 6-6', i === api.items.length - 1, function () { api.items.splice(i + 1, 0, api.items.splice(i, 1)[0]); api.render(); });
        mk('Remove', 'M18 6 6 18M6 6l12 12', false, function () { api.items.splice(i, 1); api.render(); });
        ul.appendChild(li);
      });
      ul.hidden = api.items.length === 0;
      if (onChange) onChange(api.items);
    };
    return api;
  };

  SK.sleep = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };

  // Tools without a file (calculators, typing test): record "used" once per page per action name
  var usedOnce = {};
  SK.used = function (name, data) {
    usedTool = true;
    if (usedOnce[name]) return; usedOnce[name] = 1;
    SK.track('action', Object.assign({ name: name }, data || {}));
  };

  // Copy text to the clipboard and briefly change the button label
  SK.copy = function (text, btn) {
    function done(ok) {
      if (!btn) return;
      var old = btn.getAttribute('data-label') || btn.textContent;
      btn.setAttribute('data-label', old);
      btn.textContent = ok ? '✓ Copied' : 'Select and copy';
      setTimeout(function () { btn.textContent = old; }, 1600);
    }
    SK.used('copy');
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(text).then(function () { done(true); }, function () { done(false); });
    } else {
      var t = document.createElement('textarea'); t.value = text; t.style.position = 'fixed'; t.style.opacity = '0';
      document.body.appendChild(t); t.select();
      var ok = false; try { ok = document.execCommand('copy'); } catch (e) {}
      t.remove(); done(ok);
    }
  };

  // Best-quality JPG under `limit` bytes. draw(w, h) must return a canvas of that size.
  // Shrinks the pixels step by step if the quality would get too low. Returns {blob, canvas}.
  SK.jpegUnder = async function (draw, w, h, limit, keepSize) {
    async function fit(c) {
      var lo = 0.05, hi = 0.92;
      var b = await SK.canvasToBlob(c, 'image/jpeg', hi);
      if (b.size <= limit) return { blob: b, q: hi };
      b = await SK.canvasToBlob(c, 'image/jpeg', lo);
      if (b.size > limit) return null;
      var best = { blob: b, q: lo };
      for (var i = 0; i < 7; i++) {
        var mid = (lo + hi) / 2;
        b = await SK.canvasToBlob(c, 'image/jpeg', mid);
        if (b.size <= limit) { best = { blob: b, q: mid }; lo = mid; } else hi = mid;
      }
      return best;
    }
    var fallback = null;
    for (var tries = 0; tries < 30; tries++) {
      var c = draw(w, h), r = await fit(c);
      if (r && (r.q >= 0.5 || keepSize)) return { blob: r.blob, canvas: c };
      if (r && !fallback) fallback = { blob: r.blob, canvas: c };
      if (keepSize || Math.max(w, h) < 60) break;
      w = Math.max(16, Math.round(w * 0.85)); h = Math.max(16, Math.round(h * 0.85));
    }
    return fallback;
  };

  // Signature photo -> canvas with pure white paper, darker ink, cropped to the ink (with a margin).
  // clean=false keeps the original colours but still crops.
  SK.cleanSignature = function (img, clean) {
    var max = 1600, iw = img.naturalWidth || img.width, ih = img.naturalHeight || img.height;
    var s = Math.min(1, max / Math.max(iw, ih)), w = Math.round(iw * s), h = Math.round(ih * s);
    var c = document.createElement('canvas'); c.width = w; c.height = h;
    var x = c.getContext('2d', { willReadFrequently: true });
    x.fillStyle = '#fff'; x.fillRect(0, 0, w, h); x.drawImage(img, 0, 0, w, h);
    var d = x.getImageData(0, 0, w, h), p = d.data, i, hist = new Array(256).fill(0);
    for (i = 0; i < p.length; i += 4) hist[(p[i] * 0.3 + p[i + 1] * 0.59 + p[i + 2] * 0.11) | 0]++;
    // Paper brightness = a high percentile; ink threshold sits well below it
    var n = w * h, acc = 0, paper = 255;
    for (i = 255; i >= 0; i--) { acc += hist[i]; if (acc > n * 0.5) { paper = i; break; } }
    var thr = paper * 0.72, minX = w, minY = h, maxX = -1, maxY = -1;
    for (var y = 0; y < h; y++) for (var xx = 0; xx < w; xx++) {
      i = (y * w + xx) * 4;
      var g = p[i] * 0.3 + p[i + 1] * 0.59 + p[i + 2] * 0.11;
      var ink = g < thr;
      if (ink) { if (xx < minX) minX = xx; if (xx > maxX) maxX = xx; if (y < minY) minY = y; if (y > maxY) maxY = y; }
      if (clean) {
        if (!ink) { p[i] = p[i + 1] = p[i + 2] = 255; }
        else { var k = Math.max(0, Math.min(1, g / thr)); var v = Math.round(25 + 60 * k * k);
          // keep blue ink blue-ish, everything else near-black
          var blue = p[i + 2] > p[i] + 25 && p[i + 2] > p[i + 1] + 10;
          p[i] = blue ? Math.round(v * 0.4) : v; p[i + 1] = blue ? Math.round(v * 0.5) : v; p[i + 2] = blue ? Math.min(255, v + 90) : v; }
      }
    }
    if (clean) x.putImageData(d, 0, 0);
    if (maxX < 0) return c; // no ink found: return the whole picture
    var m = Math.round(Math.max(maxX - minX, maxY - minY) * 0.08) + 6;
    minX = Math.max(0, minX - m); minY = Math.max(0, minY - m); maxX = Math.min(w - 1, maxX + m); maxY = Math.min(h - 1, maxY + m);
    var o = document.createElement('canvas'); o.width = maxX - minX + 1; o.height = maxY - minY + 1;
    o.getContext('2d').drawImage(c, minX, minY, o.width, o.height, 0, 0, o.width, o.height);
    return o;
  };

  // Some forms need a MINIMUM size (e.g. "10KB to 20KB"). A tiny JPG is padded with a harmless
  // comment block so the picture is unchanged but the file reaches `min` bytes.
  SK.padJpeg = async function (blob, min) {
    if (blob.size >= min) return blob;
    var b = new Uint8Array(await blob.arrayBuffer());
    if (b[0] !== 0xFF || b[1] !== 0xD8) return blob;
    var need = min - b.length + 64, parts = [b.subarray(0, 2)];
    while (need > 0) {
      var len = Math.min(65533, need), seg = new Uint8Array(len + 4);
      seg[0] = 0xFF; seg[1] = 0xFE; seg[2] = ((len + 2) >> 8) & 255; seg[3] = (len + 2) & 255;
      seg.fill(32, 4); parts.push(seg); need -= len + 4;
    }
    parts.push(b.subarray(2));
    return new Blob(parts, { type: 'image/jpeg' });
  };

  // ---- Share with a friend + install as an app ----
  var installEvt = null;
  window.addEventListener('beforeinstallprompt', function (e) {
    e.preventDefault(); installEvt = e;
    document.querySelectorAll('[data-install]').forEach(function (b) { b.hidden = false; });
  });
  window.addEventListener('appinstalled', function () { SK.track('share', { via: 'installed' }, true); });
  document.addEventListener('DOMContentLoaded', function () {
    var hi = document.documentElement.lang === 'hi';
    var url = location.origin + location.pathname;
    var h1 = document.querySelector('h1'), what = h1 ? h1.textContent.trim() : 'DocAura';
    var text = hi ? ('मुझे यह फ़्री टूल बहुत काम का लगा: ' + what + ' — बिना लॉगिन, बिना वॉटरमार्क 👉 ')
                  : ('Found this free tool really useful: ' + what + ' — no login, no watermark 👉 ');
    document.querySelectorAll('[data-share]').forEach(function (b) {
      var via = b.getAttribute('data-share');
      if (via === 'whatsapp') b.href = 'https://wa.me/?text=' + encodeURIComponent(text + url);
      if (via === 'telegram') b.href = 'https://t.me/share/url?url=' + encodeURIComponent(url) + '&text=' + encodeURIComponent(text);
      if (via === 'native' && navigator.share) b.hidden = false;
      b.addEventListener('click', function (e) {
        SK.track('share', { via: via }, true);
        if (via === 'copy') { e.preventDefault(); SK.copy(url, b); }
        if (via === 'native') { e.preventDefault(); navigator.share({ title: what, text: text, url: url }).catch(function () {}); }
      });
    });
    document.querySelectorAll('[data-install]').forEach(function (b) {
      if (installEvt) b.hidden = false;
      b.addEventListener('click', function () {
        if (!installEvt) return;
        installEvt.prompt(); SK.track('share', { via: 'install-prompt' }, true);
        installEvt.userChoice.finally(function () { installEvt = null; b.hidden = true; });
      });
    });
  });
  // Offline support + "install as app": tiny service worker (pages always load fresh when online)
  if ('serviceWorker' in navigator && location.protocol === 'https:') {
    window.addEventListener('load', function () { navigator.serviceWorker.register(ROOT + 'sw.js').catch(function () {}); });
  }

  window.SK = SK;
})();
