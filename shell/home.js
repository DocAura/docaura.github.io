(function () {
  var N = window.Capacitor && Capacitor.Plugins && Capacitor.Plugins.DocAuraNative;
  var INFO = window.TOOL_INFO || {};
  var FOR_IMAGE = ['resize-image', 'passport-photo', 'signature-resize', 'jpg-to-pdf', 'white-background-photo', 'image-converter', 'image-to-text', 'photo-with-name-and-date'];
  var FOR_PDF = ['compress-pdf', 'merge-pdf', 'split-pdf', 'pdf-to-jpg', 'sign-pdf', 'organize-pdf', 'pdf-to-word', 'page-numbers', 'protect-pdf', 'unlock-pdf'];
  var $ = function (s) { return document.querySelector(s); };

  // ---- tabs ----
  function show(t) {
    if (!document.getElementById(t)) t = 'home';
    document.querySelectorAll('.tab').forEach(function (s) { s.hidden = s.id !== t; });
    document.querySelectorAll('.tabs a').forEach(function (a) { a.toggleAttribute('aria-current', a.dataset.t === t); });
    if (t === 'files') loadFiles();
    window.scrollTo(0, 0);
  }
  window.addEventListener('hashchange', function () { show(location.hash.slice(1)); });
  show(location.hash.slice(1) || 'home');

  function card(slug) {
    var i = INFO[slug]; if (!i) return '';
    return '<a class="q" href="' + slug + '/index.html" data-s="' + slug + '"><span class="ic">' + i.icon + '</span><span>' + i.name + '</span></a>';
  }

  // ---- recent ----
  try {
    var rec = JSON.parse(localStorage.getItem('docaura-recent') || '[]').filter(function (r) { return INFO[r.s]; }).slice(0, 4);
    if (rec.length) { $('#recent').innerHTML = rec.map(function (r) { return card(r.s); }).join(''); $('#recent-wrap').hidden = false; }
  } catch (e) {}

  // ---- search ----
  $('#q').addEventListener('input', function () {
    var q = this.value.toLowerCase().trim();
    document.querySelectorAll('#list .row').forEach(function (r) { r.hidden = q && r.dataset.k.indexOf(q) === -1; });
    document.querySelectorAll('#list .grp').forEach(function (g) { g.hidden = !g.querySelector('.row:not([hidden])'); });
  });

  // ---- toast ----
  function toast(m) { var t = $('#toast'); t.textContent = m; t.hidden = false; clearTimeout(t._h); t._h = setTimeout(function () { t.hidden = true; }, 3500); }

  // ---- open a file → choose tool → hand the file to that tool ----
  var picked = [];
  function chooser(files) {
    picked = files.filter(Boolean); if (!picked.length) return;
    var pdf = picked.every(function (f) { return /pdf/i.test(f.type) || /\.pdf$/i.test(f.name); });
    var img = picked.every(function (f) { return /^image\//.test(f.type) || /\.(jpe?g|png|webp|heic|heif)$/i.test(f.name); });
    if (!pdf && !img) { toast('Please choose a photo or a PDF'); return; }
    $('#sh-f').textContent = picked.length > 1 ? picked.length + ' files selected' : picked[0].name;
    $('#sh-list').innerHTML = (pdf ? FOR_PDF : FOR_IMAGE).map(card).join('');
    $('#sheet').hidden = false;
  }
  function closeSheet() { $('#sheet').hidden = true; }
  $('#sh-x').onclick = closeSheet;
  $('#sheet').addEventListener('click', function (e) { if (e.target.id === 'sheet') closeSheet(); });
  $('#sh-list').addEventListener('click', function (e) {
    var a = e.target.closest('a.q'); if (!a) return;
    e.preventDefault();
    var meta = picked.map(function (f) { return { name: f.name, type: f.type || (/\.pdf$/i.test(f.name) ? 'application/pdf' : 'image/jpeg') }; });
    caches.open('docaura-inbox').then(function (c) {
      return Promise.all(picked.map(function (f, i) { return c.put('/__inbox/' + i, new Response(f, { headers: { 'content-type': meta[i].type } })); }))
        .then(function () { return c.put('/__inbox/meta', new Response(JSON.stringify(meta), { headers: { 'content-type': 'application/json' } })); });
    }).then(function () { location.href = a.dataset.s + '/index.html?shared=1'; })
      .catch(function () { location.href = a.dataset.s + '/index.html'; });
  });
  ['#pick', '#cam'].forEach(function (id) {
    $(id).addEventListener('change', function () { chooser([].slice.call(this.files || [])); this.value = ''; });
  });

  // ---- files shared from other apps (Share → DocAura, Open with → DocAura) ----
  function fromB64(o) {
    var bin = atob(o.data), u = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
    return new File([u], o.name || 'file', { type: o.mime || '' });
  }
  function checkShared() {
    if (!N) return;
    N.getShared().then(function (r) { if (r && r.file) { show('home'); chooser([fromB64(r.file)]); } }).catch(function () {});
  }
  checkShared();
  window.addEventListener('docaura-shared', checkShared);

  // ---- My files ----
  function size(n) { return n > 1048576 ? (n / 1048576).toFixed(1) + ' MB' : Math.max(1, Math.round(n / 1024)) + ' KB'; }
  function when(t) { var d = new Date(t); return d.toLocaleDateString(undefined, { day: 'numeric', month: 'short' }) + ', ' + d.toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' }); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function loadFiles() {
    var box = $('#flist');
    if (!N) { box.innerHTML = '<p class="empty">My files is available in the Android app.</p>'; return; }
    N.list().then(function (r) {
      var fs = r.files || [];
      if (!fs.length) { box.innerHTML = '<div class="empty"><div class="big-emoji">📂</div><b>No files yet</b><p>Files you create with any tool will show up here.</p><a class="btn" href="#home">Start with a tool</a></div>'; return; }
      box.innerHTML = fs.map(function (f) {
        var ext = (f.name.split('.').pop() || '').toUpperCase();
        return '<div class="file" data-n="' + esc(f.name) + '"><span class="ext ' + (ext === 'PDF' ? 'pdf' : '') + '">' + esc(ext.slice(0, 4)) + '</span>' +
          '<button type="button" class="fn" data-a="open"><b>' + esc(f.name) + '</b><small>' + size(f.size) + ' · ' + when(f.time) + '</small></button>' +
          '<button type="button" class="ia" data-a="share" aria-label="Share"><svg viewBox="0 0 24 24"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="M8.6 13.5l6.8 4M15.4 6.5l-6.8 4"/></svg></button>' +
          '<button type="button" class="ia" data-a="del" aria-label="Delete"><svg viewBox="0 0 24 24"><path d="M3 6h18M8 6V4h8v2M6 6l1 14h10l1-14"/></svg></button></div>';
      }).join('');
    });
  }
  $('#flist').addEventListener('click', function (e) {
    var b = e.target.closest('button[data-a]'); if (!b) return;
    var row = b.closest('.file'), name = row.dataset.n, a = b.dataset.a;
    if (a === 'open') N.open({ name: name }).catch(function () { toast('No app on this phone can open this file'); });
    if (a === 'share') N.share({ name: name });
    if (a === 'del') {
      if (!b.classList.contains('sure')) { b.classList.add('sure'); toast('Tap delete again to remove it from My files'); setTimeout(function () { b.classList.remove('sure'); }, 3000); return; }
      N.remove({ name: name }).then(function () { toast('Removed from My files (the copy in Downloads stays)'); loadFiles(); });
    }
  });
})();
// Self-check: can the app load the files the tools need? If not, say so plainly (helps us fix it).
(function () {
  fetch('assets/css/style.css', { cache: 'no-store' }).then(function (r) {
    if (!r.ok) throw new Error('HTTP ' + r.status);
    return r.text();
  }).then(function (t) {
    if (t.length < 1000) throw new Error('short file ' + t.length);
  }).catch(function (e) {
    var d = document.createElement('div'); d.className = 'note';
    d.style.cssText = 'background:#fff3f3;border-color:#f3c0c0;color:#8a1c1c;margin-top:12px';
    d.textContent = 'App check: tool files could not load (' + (e && e.message || e) + ', page ' + location.href + '). Please send us a screenshot.';
    var h = document.getElementById('home'); if (h) h.appendChild(d);
  });
})();
