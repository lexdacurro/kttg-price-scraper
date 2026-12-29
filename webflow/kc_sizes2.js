(function () {
  var KC = window.KC, $ = KC.$, $$ = KC.$$, D = document;
  /* Product page: "Select Screen Size" pills */
  function page() {
    var p = $('[data-kc-page]'), s = KC.sizes(p);
    if (!p || !s.length || p.dataset.kcSz) return;
    p.dataset.kcSz = '1';
    var t = $('[data-product-title]', p); p.dataset.kcBase = t ? t.textContent.trim() : '';
    var box = D.createElement('div'); box.className = 'kcs-list';
    box.innerHTML = '<div class="text-block-9"><strong>Select Screen Size</strong></div><div class="size-pill-list" style="margin-top:10px">' +
      s.map(function (x) { return '<div class="size-pill" role="button" tabindex="0" data-kc-pick="' + x.size + '"><div>' + x.size + '"</div></div>'; }).join('') + '</div>';
    var at = $('.add-to-cart', p); at.parentElement.insertBefore(box, at);
    var want = new URLSearchParams(location.search).get('size'), first = s.filter(function (x) { return x.size === want; })[0] || s[0];
    KC.pickSize(p, first.size);
  }
  D.addEventListener('click', function (e) {
    var b = e.target.closest('[data-kc-pick]');
    if (b) { e.preventDefault(); e.stopPropagation(); KC.pickSize(b.closest('[data-kc-page]') || b.closest('[data-kc-tv]'), b.dataset.kcPick); return; }
    var go = e.target.closest('[data-kc-go]'), card = go && go.closest('[data-kc-tv]');
    if (card && card.dataset.kcSel) { e.preventDefault(); e.stopImmediatePropagation(); location.href = '/products/' + card.dataset.slug + '?size=' + card.dataset.kcSel; }
  }, true);
  D.addEventListener('keydown', function (e) {
    if ((e.key === 'Enter' || e.key === ' ') && e.target.closest && e.target.closest('[data-kc-pick]')) { e.preventDefault(); e.target.click(); }
  });
  D.readyState === 'loading' ? D.addEventListener('DOMContentLoaded', page) : page();
})();
