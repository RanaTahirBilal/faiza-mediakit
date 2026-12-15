/* Faiza Nadeem site: nav, reveal, filters, media modal, form. No dependencies. */
(function () {
  'use strict';
  var doc = document, root = doc.documentElement;
  var $ = function (s, c) { return (c || doc).querySelector(s); };
  var $$ = function (s, c) { return Array.prototype.slice.call((c || doc).querySelectorAll(s)); };
  var FOCUSABLE = 'a[href],button:not([disabled]),input:not([disabled]),select,textarea,[tabindex]:not([tabindex="-1"])';

  // footer year
  $$('[data-year]').forEach(function (n) { n.textContent = String(new Date().getFullYear()); });

  // ---------- mobile menu
  var toggle = $('.menu-toggle'), menu = $('#mobile-menu');
  function menuOpen() { return toggle && toggle.getAttribute('aria-expanded') === 'true'; }
  function setMenu(open) {
    if (!toggle || !menu) return;
    toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    toggle.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
    $('.menu-label', toggle).textContent = open ? 'Close' : 'Menu';
    menu.hidden = !open;
    doc.body.classList.toggle('menu-open', open);
    if (open) { var f = $(FOCUSABLE, menu); if (f) f.focus(); } else { toggle.focus(); }
  }
  if (toggle && menu) {
    toggle.addEventListener('click', function () { setMenu(!menuOpen()); });
    $$('a', menu).forEach(function (a) { a.addEventListener('click', function () { menu.hidden = true; toggle.setAttribute('aria-expanded', 'false'); doc.body.classList.remove('menu-open'); }); });
    doc.addEventListener('keydown', function (e) {
      if (!menuOpen()) return;
      if (e.key === 'Escape') { e.preventDefault(); setMenu(false); return; }
      if (e.key !== 'Tab') return;
      var f = [toggle].concat($$(FOCUSABLE, menu));
      var first = f[0], last = f[f.length - 1];
      if (e.shiftKey && doc.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && doc.activeElement === last) { e.preventDefault(); first.focus(); }
    });
    window.addEventListener('resize', function () { if (menuOpen() && window.innerWidth > 1020) setMenu(false); });
  }

  // ---------- reveal
  var reveals = $$('.reveal');
  if ('IntersectionObserver' in window && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('is-in'); io.unobserve(e.target); } });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
    reveals.forEach(function (r) { io.observe(r); });
  } else { reveals.forEach(function (r) { r.classList.add('is-in'); }); }

  // ---------- portfolio filters (state in URL hash)
  var chips = $$('.chip[data-filter]');
  if (chips.length) {
    var keys = chips.map(function (c) { return c.getAttribute('data-filter'); });
    var status = $('#filter-status');
    var apply = function (key) {
      if (keys.indexOf(key) < 0) key = 'all';
      chips.forEach(function (c) { c.setAttribute('aria-pressed', c.getAttribute('data-filter') === key ? 'true' : 'false'); });
      var shown = 0;
      $$('.work-item').forEach(function (it) {
        var tags = (it.getAttribute('data-tags') || '').split(' ');
        var show = key === 'all' || tags.indexOf(key) > -1;
        it.hidden = !show; if (show) shown++;
      });
      $$('.pf-group').forEach(function (g) { g.hidden = !$('.work-item:not([hidden])', g); });
      if (status) status.textContent = shown + (shown === 1 ? ' item shown' : ' items shown');
    };
    chips.forEach(function (c) {
      c.addEventListener('click', function () {
        var k = c.getAttribute('data-filter');
        try { history.replaceState(null, '', k === 'all' ? location.pathname + location.search : '#' + k); } catch (e) { location.hash = k; }
        apply(k);
      });
    });
    var fromHash = function () { apply(location.hash.replace('#', '').toLowerCase() || 'all'); };
    window.addEventListener('hashchange', fromHash);
    fromHash();
  }

  // ---------- media modal (reels + lightbox)
  var modal = $('#modal');
  if (modal) {
    var media = $('.modal-media', modal), titleEl = $('.modal-title', modal), metaEl = $('.modal-meta', modal), linkEl = $('.modal-link', modal);
    var closeBtn = $('.modal-close', modal), prevBtn = $('.modal-prev', modal), nextBtn = $('.modal-next', modal);
    var list = [], idx = -1, opener = null, touchX = null;
    var siblings = ['header', 'main', 'footer'];

    var render = function () {
      var el = list[idx]; if (!el) return;
      media.innerHTML = '';
      var kind = el.getAttribute('data-kind');
      if (kind === 'video') {
        var id = el.getAttribute('data-id');
        var f = doc.createElement('iframe');
        f.src = 'https://www.instagram.com/reel/' + id + '/embed/';
        f.title = el.getAttribute('data-title') + ', Instagram reel';
        f.setAttribute('allowfullscreen', ''); f.setAttribute('allow', 'encrypted-media; picture-in-picture');
        f.setAttribute('scrolling', 'no');
        media.appendChild(f);
        linkEl.href = 'https://www.instagram.com/reel/' + id + '/'; linkEl.hidden = false;
      } else {
        var im = doc.createElement('img');
        im.src = el.getAttribute('data-src'); im.alt = el.getAttribute('data-alt') || '';
        im.width = +el.getAttribute('data-w') || 1200; im.height = +el.getAttribute('data-h') || 1600;
        media.appendChild(im); linkEl.hidden = true;
      }
      titleEl.textContent = el.getAttribute('data-title') || '';
      metaEl.textContent = el.getAttribute('data-meta') || '';
      var multi = list.length > 1;
      prevBtn.hidden = nextBtn.hidden = !multi;
    };
    var open = function (el) {
      var scope = el.closest('[data-gallery]') || doc;
      list = $$('[data-open]', scope).filter(function (b) { return !b.closest('[hidden]'); });
      idx = list.indexOf(el); opener = el;
      modal.hidden = false; doc.body.style.overflow = 'hidden';
      siblings.forEach(function (s) { var n = $(s); if (n) n.setAttribute('inert', ''); });
      render(); closeBtn.focus();
    };
    var close = function () {
      modal.hidden = true; media.innerHTML = ''; doc.body.style.overflow = '';
      siblings.forEach(function (s) { var n = $(s); if (n) n.removeAttribute('inert'); });
      if (opener) opener.focus();
    };
    var step = function (d) { if (list.length < 2) return; idx = (idx + d + list.length) % list.length; opener = list[idx]; render(); };

    $$('[data-open]').forEach(function (b) { b.addEventListener('click', function () { open(b); }); });
    closeBtn.addEventListener('click', close);
    prevBtn.addEventListener('click', function () { step(-1); });
    nextBtn.addEventListener('click', function () { step(1); });
    modal.addEventListener('click', function (e) { if (e.target === modal) close(); });
    doc.addEventListener('keydown', function (e) {
      if (modal.hidden) return;
      if (e.key === 'Escape') { e.preventDefault(); close(); }
      else if (e.key === 'ArrowLeft') { step(-1); }
      else if (e.key === 'ArrowRight') { step(1); }
      else if (e.key === 'Tab') {
        var f = $$(FOCUSABLE, modal).filter(function (n) { return !n.hidden && n.offsetParent !== null; });
        if (!f.length) return;
        var first = f[0], last = f[f.length - 1];
        if (e.shiftKey && doc.activeElement === first) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && doc.activeElement === last) { e.preventDefault(); first.focus(); }
        else if (!modal.contains(doc.activeElement)) { e.preventDefault(); first.focus(); }
      }
    });
    modal.addEventListener('touchstart', function (e) { touchX = e.changedTouches[0].clientX; }, { passive: true });
    modal.addEventListener('touchend', function (e) {
      if (touchX === null) return;
      var dx = e.changedTouches[0].clientX - touchX; touchX = null;
      if (Math.abs(dx) > 50) step(dx < 0 ? 1 : -1);
    }, { passive: true });
  }

  // ---------- collaboration form
  var form = $('#collab-form');
  if (form) {
    var map = {}; try { map = JSON.parse(form.getAttribute('data-service-map') || '{}'); } catch (e) {}
    var qs = new URLSearchParams(location.search).get('service');
    if (qs && map[qs]) { $('#f-type').value = map[qs]; }
    var statusBox = $('#form-status'), btn = $('button[type=submit]', form);
    var email = form.getAttribute('data-email');
    var rules = [
      ['f-name', 'e-name', 'Please enter your full name.'],
      ['f-brand', 'e-brand', 'Please enter your brand or company.'],
      ['f-email', 'e-email', 'Please enter a valid business email.'],
      ['f-type', 'e-type', 'Please choose a collaboration type.'],
      ['f-msg', 'e-msg', 'Please describe your project.']
    ];
    var valid = function () {
      var ok = true, firstBad = null;
      rules.forEach(function (r) {
        var inp = $('#' + r[0]), err = $('#' + r[1]), v = (inp.value || '').trim(), good = !!v;
        if (r[0] === 'f-email') good = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v);
        err.hidden = good; err.textContent = good ? '' : r[2];
        if (good) { inp.removeAttribute('aria-invalid'); inp.removeAttribute('aria-describedby'); }
        else { inp.setAttribute('aria-invalid', 'true'); inp.setAttribute('aria-describedby', r[1]); ok = false; if (!firstBad) firstBad = inp; }
      });
      if (firstBad) firstBad.focus();
      return ok;
    };
    var show = function (cls, title, text, withMail) {
      statusBox.innerHTML = '';
      var box = doc.createElement('div'); box.className = 'status-box ' + cls;
      var h = doc.createElement('h2'); h.textContent = title; box.appendChild(h);
      var p = doc.createElement('p'); p.textContent = text + (withMail ? ' ' : ''); box.appendChild(p);
      if (withMail) { var a = doc.createElement('a'); a.href = 'mailto:' + email; a.className = 'mail'; a.textContent = email; p.appendChild(a); }
      statusBox.appendChild(box); statusBox.focus();
    };
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      if ($('#f-honey').value) return; // bot
      if (!valid()) return;
      var data = {};
      $$('input,select,textarea', form).forEach(function (el) {
        if (!el.name || el.name === '_honey') return;
        data[el.name] = el.value;
      });
      btn.disabled = true; var label = btn.textContent; btn.textContent = 'Sending';
      statusBox.innerHTML = '';
      var ctl = (typeof AbortController !== 'undefined') ? new AbortController() : null;
      var timer = setTimeout(function () { if (ctl) ctl.abort(); }, 20000);
      fetch(form.getAttribute('data-endpoint'), {
        method: 'POST', headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
        body: JSON.stringify(data), signal: ctl ? ctl.signal : undefined
      }).then(function (res) {
        return res.json().then(function (j) { return { ok: res.ok, j: j }; }, function () { return { ok: false, j: null }; });
      }).then(function (r) {
        if (r.ok && r.j && (r.j.success === true || r.j.success === 'true')) {
          form.reset();
          show('ok', 'Thank you, your message has been sent.', 'I will review it and reply to the business email you provided.', false);
        } else { throw new Error('send failed'); }
      }).catch(function () {
        show('bad', 'Your message was not sent.', 'Sorry, the form could not send your message. Please email me directly instead:', true);
      }).then(function () { clearTimeout(timer); btn.disabled = false; btn.textContent = label; });
    });
  }
})();
