(function () {
  var KC = window.KC, $ = KC.$, $$ = KC.$$, esc = KC.esc, busy = false;
  KC.paint = function () {
    if (busy) return; busy = true;
    var l = KC.get(), n = l.reduce(function (a, i) { return a + i.qty; }, 0), wf = KC.wfCount();
    $$('.w-commerce-commercecartcontainer').forEach(function (box) {
      var fw = $('.w-commerce-commercecartformwrapper', box); if (!fw) return;
      var d = $('.kct-drawer', box);
      if (!d) { d = document.createElement('div'); d.className = 'kct-drawer'; fw.insertBefore(d, fw.firstChild); }
      d.innerHTML = l.length ? l.map(function (i) {
        return '<div class="kct-row" data-slug="' + esc(i.slug) + '">' + (i.img ? '<img src="' + esc(i.img) + '" alt="">' : '<span></span>') +
          '<div><div class="kct-name">' + esc(i.name) + '</div><div class="kct-meta">' + (i.price > 0 ? KC.money(i.price) : 'Price on request') + '</div>' +
          '<button type="button" class="kct-rm" data-kc-rm>Remove</button></div><div class="kct-qtyd"><button type="button" data-kc-d="-1" aria-label="Decrease">−</button><span>' +
          i.qty + '</span><button type="button" data-kc-d="1" aria-label="Increase">+</button></div></div>';
      }).join('') + '<a class="kct-go" href="/confirm-order">Continue to checkout</a>' : '';
      box.classList.toggle('kct-has', l.length > 0);
      box.classList.toggle('kct-wf', wf > 0);
    });
    var kcSum = l.reduce(function (a, i) { return a + (+i.price || 0) * i.qty; }, 0);
    if (!$('[data-ko-items]')) $$('.w-commerce-commercecartordervalue').forEach(function (v) {
      if (v.textContent !== v.dataset.kcSet) v.dataset.kcWf = v.textContent;
      var t = '$ ' + (KC.num(v.dataset.kcWf) + kcSum).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + ' USD';
      v.textContent = t; v.dataset.kcSet = t;
    });
    $$('.w-commerce-commercecartopenlink').forEach(function (a) {
      var o = $('.w-commerce-commercecartopenlinkcount:not(.kct-count)', a); if (!o) return;
      var c = $('.kct-count', a);
      if (!c) { c = o.cloneNode(false); c.className = o.className + ' kct-count'; c.removeAttribute('data-wf-bindings'); c.removeAttribute('data-count-hide-rule'); a.appendChild(c); }
      c.textContent = wf + n; a.classList.toggle('kct-on', n > 0);
    });
    busy = false;
  };
})();
