/* DocAura "Open a file": receives files shared from other apps (share target), opened with DocAura
   (file handler / launchQueue) or picked here, shows them, and sends them to the chosen tool.
   Files are kept only in this phone's browser storage (Cache Storage) until a tool picks them up. */
(function () {
  var INBOX = 'docaura-inbox';
  var ROOT = (document.querySelector('script[data-root]') || {}).getAttribute ? document.querySelector('script[data-root]').getAttribute('data-root') : './';
  ROOT = ROOT || './';
  var listEl = document.getElementById('open-list'), filesBox = document.getElementById('open-files');
  var toolsBox = document.getElementById('open-tools'), grid = document.getElementById('open-grid');
  var input = document.getElementById('open-input');

  var IMAGE_TOOLS = [
    ['resize-image', '📏', 'Resize to KB', 'Make it 20KB, 50KB or any size'],
    ['passport-photo', '🪪', 'Passport photo', 'Crop to passport or visa size'],
    ['signature-resize', '✍️', 'Signature resize', '10KB to 20KB for exam forms'],
    ['white-background-photo', '⬜', 'White background', 'For exam and ID photos'],
    ['remove-background', '✨', 'Remove background', 'Cut out the person'],
    ['jpg-to-pdf', '📄', 'Photos to PDF', 'Turn photos into one PDF'],
    ['image-converter', '🔁', 'Convert image', 'JPG, PNG, WEBP'],
    ['image-to-text', '🔤', 'Image to text', 'Copy text from a photo'],
    ['photo-signature-joiner', '🧩', 'Join photo & signature', 'One image for forms']
  ];
  var PDF_TOOLS = [
    ['compress-pdf', '🗜️', 'Compress PDF', 'Make it 100KB, 200KB or less'],
    ['merge-pdf', '➕', 'Merge PDFs', 'Join several into one'],
    ['split-pdf', '✂️', 'Split PDF', 'Take out the pages you need'],
    ['pdf-to-jpg', '🖼️', 'PDF to JPG', 'Save pages as photos'],
    ['sign-pdf', '🖊️', 'Sign PDF', 'Add your signature'],
    ['edit-pdf', '📝', 'Edit PDF', 'Add text and highlights'],
    ['organize-pdf', '🔀', 'Organize pages', 'Reorder, rotate, delete'],
    ['page-numbers', '#️⃣', 'Page numbers', 'Number every page'],
    ['unlock-pdf', '🔓', 'Unlock PDF', 'Remove a password you know'],
    ['protect-pdf', '🔒', 'Protect PDF', 'Add a password'],
    ['pdf-to-word', '📃', 'PDF to Word', 'Editable document']
  ];

  function isPdf(f) { return /pdf/i.test(f.type) || /\.pdf$/i.test(f.name); }
  function size(n) { return n < 1048576 ? Math.round(n / 1024) + ' KB' : (n / 1048576).toFixed(1) + ' MB'; }

  function saveInbox(files) {
    if (!window.caches) return Promise.resolve();
    return caches.delete(INBOX).then(function () { return caches.open(INBOX); }).then(function (c) {
      var meta = files.map(function (f, i) { return { name: f.name, type: f.type || (isPdf(f) ? 'application/pdf' : 'image/jpeg') }; });
      return Promise.all(files.map(function (f, i) { return c.put('/__inbox/' + i, new Response(f, { headers: { 'content-type': meta[i].type } })); }))
        .then(function () { return c.put('/__inbox/meta', new Response(JSON.stringify(meta), { headers: { 'content-type': 'application/json' } })); });
    });
  }
  function readInbox() {
    if (!window.caches) return Promise.resolve([]);
    return caches.open(INBOX).then(function (c) {
      return c.match('/__inbox/meta').then(function (m) {
        if (!m) return [];
        return m.json().then(function (meta) {
          return Promise.all(meta.map(function (x, i) {
            return c.match('/__inbox/' + i).then(function (r) { return r ? r.blob().then(function (b) { return new File([b], x.name, { type: x.type }); }) : null; });
          })).then(function (a) { return a.filter(Boolean); });
        });
      });
    }).catch(function () { return []; });
  }

  function show(files) {
    if (!files.length) return;
    listEl.innerHTML = '';
    files.forEach(function (f) {
      var row = document.createElement('div'); row.className = 'open-file';
      var th = document.createElement('span'); th.className = 'open-thumb';
      if (!isPdf(f) && /^image\/(jpe?g|png|webp|gif)$/i.test(f.type)) {
        var img = document.createElement('img'); img.alt = ''; img.src = URL.createObjectURL(f); th.appendChild(img);
      } else { th.textContent = isPdf(f) ? 'PDF' : 'IMG'; }
      var tx = document.createElement('span'); tx.className = 'open-name';
      var b = document.createElement('b'); b.textContent = f.name; var s = document.createElement('small'); s.textContent = size(f.size);
      tx.appendChild(b); tx.appendChild(s); row.appendChild(th); row.appendChild(tx); listEl.appendChild(row);
    });
    filesBox.hidden = false;
    var pdf = files.every(isPdf), tools = pdf ? PDF_TOOLS : IMAGE_TOOLS;
    grid.innerHTML = '';
    tools.forEach(function (t) {
      var a = document.createElement('a'); a.className = 'open-tool'; a.href = ROOT + t[0] + '/?shared=1';
      a.innerHTML = '<span class="open-ic" aria-hidden="true">' + t[1] + '</span><b></b><small></small>';
      a.querySelector('b').textContent = t[2]; a.querySelector('small').textContent = t[3];
      grid.appendChild(a);
    });
    toolsBox.hidden = false;
    document.getElementById('open-pick').classList.add('open-pick-small');
    if (window.SK && SK.track) SK.track('open-files', { type: pdf ? 'pdf' : 'image', count: String(files.length) });
  }

  input.addEventListener('change', function () {
    var files = Array.prototype.slice.call(input.files || []);
    if (!files.length) return;
    saveInbox(files).then(function () { show(files); });
  });

  // Opened with DocAura from a file manager (file handlers)
  if ('launchQueue' in window) {
    window.launchQueue.setConsumer(function (params) {
      if (!params.files || !params.files.length) return;
      Promise.all(params.files.map(function (h) { return h.getFile(); })).then(function (files) { return saveInbox(files).then(function () { show(files); }); });
    });
  }
  // Shared from another app (the service worker already put the files in the inbox)
  readInbox().then(show);
})();
