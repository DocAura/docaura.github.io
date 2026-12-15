/* DocAura native bridge: runs on every tool page inside the Android app. */
(function () {
  var N = window.Capacitor && Capacitor.Plugins && Capacitor.Plugins.DocAuraNative;
  var PAGES = window.APP_PAGES || [];

  function toast(msg, actions) {
    var t = document.createElement('div'); t.className = 'na-toast'; t.setAttribute('role', 'status');
    t.innerHTML = '<span>' + msg + '</span>';
    (actions || []).forEach(function (a) {
      var b = document.createElement('button'); b.type = 'button'; b.textContent = a[0];
      b.onclick = function () { a[1](); t.remove(); }; t.appendChild(b);
    });
    document.body.appendChild(t);
    setTimeout(function () { t.classList.add('out'); setTimeout(function () { t.remove(); }, 400); }, 7000);
  }
  window.naToast = toast;

  function b64(blob) {
    return new Promise(function (ok, bad) {
      var r = new FileReader();
      r.onload = function () { ok(String(r.result).split(',')[1] || ''); };
      r.onerror = bad; r.readAsDataURL(blob);
    });
  }

  // Downloads: save into Downloads/DocAura + My files, then offer Open / Share
  function hook() {
    if (!window.SK || !SK.download || SK.download.__native || !N) return false;
    var web = SK.download;
    SK.download = function (blob, filename) {
      filename = SK.safeName ? SK.safeName(filename) : filename;
      b64(blob).then(function (data) {
        return N.save({ name: filename, mime: blob.type || '', data: data });
      }).then(function (r) {
        toast('✅ Saved to ' + r.where, [['Open', function () { N.open({ name: r.name }); }], ['Share', function () { N.share({ name: r.name }); }]]);
        try { SK.track && SK.track('download', { type: (filename.split('.').pop() || ''), app: 1 }); } catch (e) {}
        document.querySelectorAll('[data-share-after][hidden]').forEach(function (el) { el.hidden = false; });
      }).catch(function () { web(blob, filename); });
    };
    SK.download.__native = true;
    return true;
  }
  if (!hook()) document.addEventListener('DOMContentLoaded', hook);

  document.addEventListener('DOMContentLoaded', function () {
    // Links to pages not inside the app open on the website, in the phone's browser
    document.querySelectorAll('a[href]').forEach(function (a) {
      var u; try { u = new URL(a.getAttribute('href'), location.href); } catch (e) { return; }
      if (u.origin !== location.origin) return;
      var seg = u.pathname.replace(/^\/+/, '').split('/')[0];
      if (seg && seg !== 'index.html' && PAGES.indexOf(seg) === -1) a.href = 'https://docaura.online' + u.pathname + u.hash;
    });
    // Donation / support boxes are for the website only
    document.querySelectorAll('[data-support-after], .sup-chip, .support-home, .ad, ins.adsbygoogle').forEach(function (el) { el.remove(); });

    // Native tab bar
    var root = (document.querySelector('script[data-root]') || {}).getAttribute ? document.querySelector('script[data-root]').getAttribute('data-root') : '../';
    var tabs = [['index.html#home', 'M3 11l9-8 9 8v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z', 'Home'],
                ['index.html#tools', 'M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z', 'Tools'],
                ['index.html#files', 'M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z', 'My files'],
                ['index.html#about', 'M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20zM12 16v-4M12 8h.01', 'About']];
    var nav = document.createElement('nav'); nav.className = 'na-tabs';
    tabs.forEach(function (t) {
      var a = document.createElement('a'); a.href = root + t[0];
      a.innerHTML = '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="' + t[1] + '"/></svg><small>' + t[2] + '</small>';
      nav.appendChild(a);
    });
    document.body.appendChild(nav);
    document.documentElement.classList.add('native');
  });

  // Android back button: go back, or to the app home
  if (window.Capacitor && Capacitor.Plugins && Capacitor.Plugins.App) {
    Capacitor.Plugins.App.addListener('backButton', function () {
      if (history.length > 1) history.back(); else location.href = '/index.html';
    });
  }
})();
// In the app, the "Popular sizes" link lists point to website-only pages: hide them
document.addEventListener('DOMContentLoaded', function () {
  document.querySelectorAll('nav.related').forEach(function (n) { var s = n.closest('section'); (s || n).remove(); });
});

// The app's file server answers folder addresses (/tool/) with the home screen, so always link to /tool/index.html
document.addEventListener('click', function (e) {
  var a = e.target.closest && e.target.closest('a[href]'); if (!a) return;
  var u; try { u = new URL(a.getAttribute('href'), location.href); } catch (x) { return; }
  if (u.origin === location.origin && /\/$/.test(u.pathname)) { a.href = u.pathname + 'index.html' + u.search + u.hash; }
}, true);
