(function () {
  var KC = window.KC = window.KC || {};
  var D = document;
  KC.$ = function (s, r) { return (r || D).querySelector(s); };
  KC.$$ = function (s, r) { return Array.prototype.slice.call((r || D).querySelectorAll(s)); };
  KC.esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); };
  KC.num = function (t) { var n = parseFloat(String(t || '').replace(/[^0-9.]/g, '')); return isNaN(n) ? 0 : n; };
  KC.money = function (n) { return '$' + n.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }); };
  KC.get = function () { try { return JSON.parse(localStorage.getItem('kcCart') || '[]'); } catch (e) { return []; } };
  KC.set = function (l) { try { localStorage.setItem('kcCart', JSON.stringify(l)); } catch (e) {} if (KC.paint) KC.paint(); D.dispatchEvent(new CustomEvent('kc:change')); };
  KC.fixPrices = function (root) {
    KC.$$('[data-kc-price]', root).forEach(function (p) {
      if (p.dataset.kcDone) return;
      var v = KC.num(p.textContent); p.dataset.kcValue = v; p.dataset.kcDone = '1';
      p.textContent = '$ ' + v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + ' USD';
      var c = p.parentElement && KC.$('[data-contact-price]', p.parentElement);
      p.style.display = v > 0 ? '' : 'none'; if (c) c.style.display = v > 0 ? 'none' : '';
    });
  };
  KC.prepCards = function (root) {
    KC.fixPrices(root);
    KC.$$('[data-kc-sizetext]', root).forEach(function (s) {
      if (s.dataset.kcDone) return; s.dataset.kcDone = '1';
      var v = s.textContent.trim();
      if (!v || v === '0') { var b = s.closest('.badge'); if (b) b.remove(); } else if (!/"$/.test(v)) s.textContent = v + '"';
    });
  };
  KC.wfCount = function () {
    var l = KC.$('.w-commerce-commercecartlist');
    return l ? KC.$$('.w-commerce-commercecartquantity', l).reduce(function (s, q) { return s + (parseInt(q.value, 10) || 0); }, 0) : 0;
  };
  window.KirkCatalogCart = {
    items: KC.get, prepCards: KC.prepCards,
    setQty: function (slug, q) { var l = KC.get(); l.forEach(function (i) { if (i.slug === slug) i.qty = Math.max(1, q); }); KC.set(l); },
    remove: function (slug) { KC.set(KC.get().filter(function (i) { return i.slug !== slug; })); },
    clear: function () { KC.set([]); }
  };
})();
