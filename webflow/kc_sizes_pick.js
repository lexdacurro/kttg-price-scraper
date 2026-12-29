(function () {
  var KC = window.KC, $ = KC.$, $$ = KC.$$, D = document;
  /* What goes in the cart: the chosen size */
  var read = KC.readItem;
  KC.readItem = function (btn) {
    var it = read(btn), host = btn.closest('[data-kc-page]') || btn.closest('[data-kc-tv]'), s = KC.sizes(host);
    if (!it || !s.length) return it;
    var pick = host.dataset.kcSel || (s.length === 1 ? s[0].size : ''), x = s.filter(function (y) { return y.size === pick; })[0];
    if (!x) { KC.toast('Please choose a size'); return null; }
    var base = host.dataset.kcBase || it.name.replace(/^\d+"\s*/, '');
    return { slug: (host.dataset.kcSlug || host.dataset.slug) + '-' + x.model.toLowerCase(), sku: x.sku, model: x.model,
      name: x.size + '" ' + base, price: x.price, img: it.img, qty: it.qty };
  };
  function setPrice(box, v) {
    var p = $('[data-kc-price]', box), c = $('[data-contact-price]', box);
    if (!p) return;
    p.dataset.kcValue = v;
    p.textContent = '$ ' + v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + ' USD';
    p.style.display = v > 0 ? '' : 'none'; if (c) c.style.display = v > 0 ? 'none' : '';
  }
  KC.pickSize = function (host, size) {
    var s = KC.sizes(host), x = s.filter(function (y) { return y.size === size; })[0], page = host.matches('[data-kc-page]');
    var on = !!x && (page || host.dataset.kcSel !== size);
    host.dataset.kcSel = on ? size : '';
    $$('[data-kc-pick]', host).forEach(function (b) { b.classList.toggle('is-active', on && b.dataset.kcPick === size); b.setAttribute('aria-pressed', String(on && b.dataset.kcPick === size)); });
    var t = page ? $('[data-product-title]', host) : $('.text-block-11', host);
    if (t) t.textContent = (on ? size + '" ' : '') + host.dataset.kcBase;
    var lowest = Math.min.apply(null, s.map(function (y) { return y.price || Infinity; }));
    setPrice(host, on ? x.price : (isFinite(lowest) ? lowest : 0));
    if (page && on) {
      var m = $('.text-87', host); if (m) m.textContent = 'Model ' + x.model;
      var u = new URL(location.href); u.searchParams.set('size', size); history.replaceState(null, '', u);
    }
  };
})();
