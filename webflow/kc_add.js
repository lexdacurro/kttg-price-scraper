(function () {
  var KC = window.KC, $ = KC.$, $$ = KC.$$, num = KC.num, tt;
  KC.readItem = function (btn) {
    var page = btn.closest('[data-kc-page]');
    if (page) {
      var q = $('[data-kc-qty]', page), img = $('.main-product-image', page), pe = $('[data-kc-price]', page);
      return { slug: page.dataset.kcSlug, sku: page.dataset.kcSku || '', name: (($('[data-product-title]', page) || {}).textContent || '').trim(),
        model: page.dataset.kcModel || '', price: pe ? num(pe.dataset.kcValue) : 0, img: img ? (img.currentSrc || img.src) : '',
        qty: Math.max(1, parseInt(q && q.textContent, 10) || 1) };
    }
    var card = btn.closest('[data-kc-tv]');
    if (!card) return null;
    var im = $('.feature-product-image', card), pr = $('[data-kc-price]', card);
    return { slug: card.dataset.slug, sku: card.dataset.kcSku || '', name: card.dataset.name || '',
      model: (($('.text-132', card) || {}).textContent || '').replace(/^Model\s*/i, ''),
      price: pr ? num(pr.dataset.kcValue) : 0, img: im ? (im.currentSrc || im.src) : '', qty: 1 };
  };
  KC.toast = function (msg) {
    var t = $('.kct-toast');
    if (!t) { t = document.createElement('div'); t.className = 'kct-toast'; document.body.appendChild(t); }
    t.textContent = msg; t.style.display = 'block'; clearTimeout(tt); tt = setTimeout(function () { t.style.display = 'none'; }, 1800);
  };
  KC.add = function (item) {
    if (!item || !item.slug) return;
    var l = KC.get(), hit = l.filter(function (i) { return i.slug === item.slug; })[0];
    if (hit) { hit.qty += item.qty; hit.price = item.price; } else l.push(item);
    KC.set(l);
    KC.toast('Added to cart');
    var open = $$('.w-commerce-commercecartopenlink').filter(function (a) { return a.offsetParent; })[0];
    if (open) setTimeout(function () { open.click(); }, 150);
  };
})();
