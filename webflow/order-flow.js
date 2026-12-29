
/* Kirk The TV Guy: order flow (cart -> order confirmation -> checkout). Reads the live Webflow cart. */
(function () {
  var page = document.querySelector('[data-ko-items]') ? (document.querySelector('form.ko-form') ? 'checkout' : 'confirm') : null;
  if (!page) return;
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var esc = function (s) { return String(s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); };
  var num = function (t) { var n = parseFloat(String(t || '').replace(/[^0-9.]/g, '')); return isNaN(n) ? 0 : n; };
  var money = function (n) { return '$' + n.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }); };
  var sent = false, loaded = false, form = document.querySelector('form.ko-form');

  function lists() { return $$('.w-commerce-commercecartlist'); }
  function list() { var l = lists(); for (var i = 0; i < l.length; i++) if ($('.w-commerce-commercecartitem', l[i])) return l[i]; return l[0] || null; }

  function readCart() {
    var l = list(), items = [], sizes = getSizes();
    // Webflow says the cart is empty -> nothing to show (ignore its blank placeholder row)
    var emptyShown = $$('.w-commerce-commercecartemptystate').some(function (e) { return getComputedStyle(e).display !== 'none'; });
    if (l && !emptyShown) $$('.w-commerce-commercecartitem', l).forEach(function (el) {
      var info = $('.w-commerce-commercecartiteminfo', el) || el;
      var nameEl = $('.w-commerce-commercecartproductname', info);
      var priceEl = null;
      $$(':scope > div', info).forEach(function (d) { if (!priceEl && d !== nameEl && /\d/.test(d.textContent)) priceEl = d; });
      var opts = $$('.w-commerce-commercecartoptionlist li', info).map(function (li) { return li.textContent.replace(/\s+/g, ' ').replace(/\s*:\s*/, ': ').trim(); }).filter(function (o) { return /\S\s*:\s*\S/.test(o); });
      var nm = (nameEl ? nameEl.textContent : '').trim();
      if (!nm) return; // blank placeholder row, not a real item
      if (!opts.length && sizes[key(nm)] && sizes[key(nm)].length) opts = ['Size: ' + sizes[key(nm)].join(', ')];
      var q = $('.w-commerce-commercecartquantity', el);
      var img = $('.w-commerce-commercecartitemimage', el);
      var price = num(priceEl && priceEl.textContent);
      var qty = Math.max(1, parseInt(q && q.value, 10) || 1);
      items.push({ el: el, name: nm, detail: opts.join(' · '), qty: qty, price: price, img: img && img.getAttribute('src') && !/placeholder/.test(img.getAttribute('src')) ? img.getAttribute('src') : '', input: q, remove: $('[data-wf-cart-action="remove-item"]', el) });
    });
    var sub = 0; items.forEach(function (it) { sub += it.price * it.qty; });
    var ov = $('.w-commerce-commercecartordervalue');
    if (items.length && ov && num(ov.textContent) > 0) sub = num(ov.textContent);
    /* TV Catalog items (kept in this browser by the KirkCatalog scripts) */
    kcItems().forEach(function (k) {
      items.push({ kc: true, slug: k.slug, name: k.name, detail: k.model ? 'Model: ' + k.model : '', qty: Math.max(1, k.qty || 1), price: +k.price || 0, img: k.img || '' });
      sub += (+k.price || 0) * Math.max(1, k.qty || 1);
    });
    return { items: items, subtotal: sub, count: items.reduce(function (a, b) { return a + b.qty; }, 0) };
  }

  function kcItems() { try { return JSON.parse(localStorage.getItem('kcCart') || '[]'); } catch (e) { return []; } }
  function kcSave(l) { try { localStorage.setItem('kcCart', JSON.stringify(l)); } catch (e) {} if (window.KC && KC.paint) KC.paint(); }
  document.addEventListener('kc:change', function () { render(); });
  window.addEventListener('storage', function (e) { if (e.key === 'kcCart') render(); });

  /* sizes picked with the product page's size buttons (saved by the site-wide KirkOrderFlow script) */
  function key(s) { return String(s || '').toLowerCase().replace(/[^a-z0-9]/g, ''); }
  function getSizes() { try { return JSON.parse(localStorage.getItem('koSizes') || '{}'); } catch (e) { return {}; } }
  function forgetSize(name) {
    try { var m = getSizes(); delete m[key(name)]; localStorage.setItem('koSizes', JSON.stringify(m)); } catch (e) {}
  }

  function priceText(p) { return p > 0 ? money(p) : 'Price on request'; }

  function setQty(it, n) {
    if (it.kc) { var l = kcItems(); l.forEach(function (k) { if (k.slug === it.slug) k.qty = Math.max(1, n); }); kcSave(l); render(); return; }
    if (!it.input) return;
    it.input.value = n;
    ['input', 'change'].forEach(function (t) { it.input.dispatchEvent(new Event(t, { bubbles: true })); });
    if (window.jQuery) window.jQuery(it.input).trigger('change');
  }

  function render() {
    var c = readCart();
    var box = $('[data-ko-items]'), main = $('[data-ko-main]'), empty = $('[data-ko-empty]');
    if (sent) return;
    if (!c.items.length) {
      if (!loaded) return; // still waiting for Webflow to fill the cart
      if (main) main.style.display = 'none';
      if (empty) empty.style.display = 'flex';
      return;
    }
    if (main) main.style.display = '';
    if (empty) empty.style.display = 'none';
    var compact = page === 'checkout';
    box.innerHTML = c.items.map(function (it, i) {
      var thumb = it.img ? '<img class="kox-img" src="' + esc(it.img) + '" alt="">' : '<div class="kox-img kox-noimg"></div>';
      var detail = it.detail ? '<div class="kox-detail">' + it.detail.split(' · ').map(function (d) { return '<span>' + esc(d) + '</span>'; }).join('') + '</div>' : '';
      if (compact) return '<div class="kox-item kox-mini">' + thumb + '<div class="kox-info"><div class="kox-name">' + esc(it.name) + '</div>' + detail + '<div class="kox-meta">Qty ' + it.qty + ' · ' + priceText(it.price) + '</div></div></div>';
      return '<div class="kox-item" data-i="' + i + '">' + thumb +
        '<div class="kox-info"><div class="kox-name">' + esc(it.name) + '</div>' + detail +
        '<div class="kox-meta">' + priceText(it.price) + (it.price > 0 ? ' each' : '') + '</div>' +
        '<button type="button" class="kox-remove" data-act="rm">Remove</button></div>' +
        '<div class="kox-side"><div class="kox-qty" role="group" aria-label="Quantity for ' + esc(it.name) + '">' +
        '<button type="button" data-act="dec" aria-label="Decrease quantity"' + (it.qty <= 1 ? ' disabled' : '') + '>−</button>' +
        '<span aria-live="polite">' + it.qty + '</span>' +
        '<button type="button" data-act="inc" aria-label="Increase quantity">+</button></div>' +
        '<div class="kox-line">' + (it.price > 0 ? money(it.price * it.qty) : '—') + '</div></div></div>';
    }).join('');
    var cnt = $('[data-ko-count]'); if (cnt) cnt.textContent = c.count;
    var st = $('[data-ko-subtotal]'); if (st) st.textContent = c.subtotal > 0 ? money(c.subtotal) : 'On request';
    if (page === 'checkout') fillFields(c);
  }

  /* ---------- Checkout: put the order into the form fields that get emailed ---------- */
  var orderNo = (function () {
    var k = 'koOrderNo', v = null;
    try { v = sessionStorage.getItem(k); } catch (e) {}
    if (!v) {
      var d = new Date();
      v = 'KT-' + String(d.getFullYear()).slice(2) + ('0' + (d.getMonth() + 1)).slice(-2) + ('0' + d.getDate()).slice(-2) + '-' + Math.random().toString(36).slice(2, 6).toUpperCase();
      try { sessionStorage.setItem(k, v); } catch (e) {}
    }
    return v;
  })();

  function fillFields(c) {
    var set = function (n, v) { var f = $('[data-ko-f="' + n + '"]'); if (f) f.value = v; };
    for (var i = 1; i <= 8; i++) {
      var it = c.items[i - 1];
      if (it) { set('Item ' + i, it.name); set('Item ' + i + ' Detail', (it.detail || 'Standard').split(' · ').join(', ')); set('Item ' + i + ' Qty', String(it.qty)); }
    }
    set('Item Count', String(c.count));
    set('Subtotal', c.subtotal > 0 ? money(c.subtotal) : 'Price on request');
    set('Order Number', orderNo);
    set('Order Summary', c.items.map(function (it, i) {
      return (i + 1) + ') ' + it.name + ' | Detail: ' + (it.detail || 'Standard').split(' · ').join(', ') + ' | Qty: ' + it.qty + ' | ' + (it.price > 0 ? money(it.price) + ' each' : 'Price on request');
    }).join('\n'));
  }

  function clearCart() {
    kcSave([]);
    var tries = 0;
    (function next() {
      var r = $('.w-commerce-commercecartlist [data-wf-cart-action="remove-item"]');
      if (!r || tries++ > 25) return;
      r.click();
      setTimeout(next, 700);
    })();
  }

  /* ---------- Customer confirmation email (Google Apps Script -> Brevo, from sales@kirkthetvguy.com) ---------- */
  var EMAIL_HOOK = 'https://script.google.com/macros/s/AKfycbxWtlcXzv5alC0dp6qEzKnHXEaLcpVztRUagP8A65GdfeioiIJJqDshLjz28ofnP_uYRQ/exec';
  var emailData = null;
  function fv(n) { var f = form && form.elements[n]; return f && f.value ? String(f.value).trim() : ''; }
  function orderEmail(c) {
    var cityLine = [fv('City'), [fv('State'), fv('ZIP')].filter(Boolean).join(' ')].filter(Boolean).join(', ');
    return {
      key: 'kirk-orders-7Qm2', order: orderNo, name: fv('Customer Name'), email: fv('Email'), phone: fv('Phone'),
      address: [fv('Street Address'), fv('Apt Unit'), cityLine].filter(Boolean).join(', '),
      notes: fv('Notes'), subtotal: c.subtotal > 0 ? money(c.subtotal) : 'Price on request',
      items: JSON.stringify(c.items.map(function (it) { return { name: it.name, detail: (it.detail || 'Standard').split(' · ').join(', '), qty: String(it.qty) }; }))
    };
  }
  function sendEmail() {
    if (!emailData || !emailData.email) return;
    var body = new URLSearchParams(emailData);
    try { fetch(EMAIL_HOOK, { method: 'POST', mode: 'no-cors', keepalive: true, body: body }); }
    catch (e) { try { navigator.sendBeacon(EMAIL_HOOK, body); } catch (x) {} }
    emailData = null;
  }

  if (page === 'checkout') {
    var no = $('[data-ko-orderno]'); if (no) no.textContent = 'Order #' + orderNo;
    document.addEventListener('submit', function (e) {
      if (e.target !== form) return;
      var c = readCart();
      if (!c.items.length) { e.preventDefault(); e.stopImmediatePropagation(); render(); return; }
      fillFields(c);
      emailData = orderEmail(c);
      // drop unused item slots so the email only lists real items
      for (var i = c.items.length + 1; i <= 8; i++) ['', ' Detail', ' Qty'].forEach(function (x) { var f = $('[data-ko-f="Item ' + i + x + '"]'); if (f) f.parentNode.removeChild(f); });
    }, true);
    var watch = setInterval(function () {
      var done = $('.w-form-done', form.parentNode);
      if (done && getComputedStyle(done).display !== 'none' && !sent) {
        sent = true; clearInterval(watch);
        done.style.display = 'block';
        var head = $('[data-ko-head]'); if (head) head.style.display = 'none';
        var sum = $('.ko-sum'); if (sum) sum.style.display = 'none';
        var grid = $('[data-ko-main]'); if (grid) grid.style.gridTemplateColumns = '1fr';
        sendEmail();
        try { sessionStorage.removeItem('koOrderNo'); localStorage.removeItem('koSizes'); } catch (e) {}
        window.scrollTo({ top: 0, behavior: 'smooth' });
        clearCart();
      }
    }, 300);
  }

  /* ---------- Confirm page: quantity and remove act on the real cart ---------- */
  document.addEventListener('click', function (e) {
    var op = e.target.closest('[data-ko-opencart]');
    if (op) { e.preventDefault(); var o = $('.w-commerce-commercecartopenlink'); if (o) o.click(); return; }
    var b = e.target.closest('.kox-item [data-act]');
    if (!b) return;
    var it = readCart().items[+b.closest('.kox-item').getAttribute('data-i')];
    if (!it) return;
    var a = b.getAttribute('data-act');
    b.closest('.kox-item').classList.add('kox-busy');
    if (a === 'inc') setQty(it, it.qty + 1);
    else if (a === 'dec' && it.qty > 1) setQty(it, it.qty - 1);
    else if (a === 'rm' && it.kc) { kcSave(kcItems().filter(function (k) { return k.slug !== it.slug; })); render(); }
    else if (a === 'rm' && it.remove) { forgetSize(it.name); it.remove.click(); }
  });

  var mo = new MutationObserver(function () { clearTimeout(mo.t); mo.t = setTimeout(function () { if (readCart().items.length) loaded = true; render(); }, 60); });
  function start() {
    lists().forEach(function (l) { mo.observe(l, { childList: true, subtree: true, attributes: true, attributeFilter: ['value'] }); });
    render();
    setTimeout(function () { loaded = true; render(); }, 2500);
  }
  document.readyState === 'loading' ? document.addEventListener('DOMContentLoaded', start) : start();
})();
