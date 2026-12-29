(function () {
  var KC = window.KC, $ = KC.$, $$ = KC.$$;
  function start() {
    KC.prepCards(document);
    var page = $('[data-kc-page]');
    if (page) {
      $$('.text-91', page).forEach(function (t) { if (!t.textContent.trim()) t.parentElement.style.display = 'none'; });
      var urls = (page.dataset.kcGallery || '').split(/\s+/).filter(Boolean), main = $('.main-product-image', page);
      if (main && urls.length) {
        var row = document.createElement('div'); row.className = 'kct-thumbs';
        row.innerHTML = [main.currentSrc || main.src].concat(urls).map(function (u, i) { return '<img src="' + KC.esc(u) + '" alt="" tabindex="0"' + (i ? '' : ' class="is-on"') + '>'; }).join('');
        main.insertAdjacentElement('afterend', row);
        row.addEventListener('click', function (e) {
          var im = e.target.closest('img'); if (!im) return;
          main.removeAttribute('srcset'); main.removeAttribute('sizes'); main.src = im.src;
          $$('img', row).forEach(function (x) { x.classList.toggle('is-on', x === im); });
        });
      }
    }
    KC.paint();
    $$('.w-commerce-commercecartlist').forEach(function (l) {
      new MutationObserver(function () { clearTimeout(l.kcT); l.kcT = setTimeout(KC.paint, 80); }).observe(l, { childList: true, subtree: true, attributes: true, attributeFilter: ['value'] });
    });
    setTimeout(KC.paint, 1500);
  }
  document.readyState === 'loading' ? document.addEventListener('DOMContentLoaded', start) : start();
})();
