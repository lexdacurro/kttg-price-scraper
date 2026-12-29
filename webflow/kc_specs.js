(function () {
  var D = document;
  function el(tag, cls, txt) { var e = D.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function split(t) {
    t = t.replace(/\s+/g, ' ').trim();
    var m = t.match(/^([^:]{1,70}):\s*(.+)$/);
    if (m) return [m[1].trim(), m[2].trim()];
    m = t.match(/^(.{2,100}?)\s+((?:\d|Yes\b|No\b|Up to|Under|AC \d|"|\$)[\s\S]*)$/);
    return m ? [m[1], m[2]] : null;
  }
  function run() {
    var page = D.querySelector('[data-kc-page]'), pane = D.querySelector('[data-kc-specs]');
    if (!page || !pane) return;
    /* move the Specifications section out of the overview text */
    var rt = D.querySelector('[data-pane="overview"] .w-richtext'), start = null;
    if (rt) [].some.call(rt.children, function (c) { if (/^H[1-6]$/.test(c.tagName) && /^\s*specifications\s*$/i.test(c.textContent)) { start = c; return true; } });
    var groups = [], g = null;
    function group(name) { g = { name: name, rows: [] }; groups.push(g); }
    function row(t) {
      if (!t) return; if (!g) group('General');
      var s = split(t);
      if (s) g.rows.push(s);
      else if (t.length <= 40 && !/\d/.test(t)) g.rows.push([t, null]);
      else g.rows.push([null, t]);
    }
    if (start) {
      var n = start.nextElementSibling; start.remove();
      while (n) {
        var nx = n.nextElementSibling, t = n.textContent.replace(/\s+/g, ' ').trim();
        if (/^H[1-6]$/.test(n.tagName)) { var s = split(t); if (s && !/^[^:]+:\s*$/.test(t) && /:/.test(t)) row(t); else group(t.replace(/:\s*$/, '')); }
        else if (/^(UL|OL)$/.test(n.tagName)) n.querySelectorAll('li').forEach(function (li) { row(li.textContent.replace(/\s+/g, ' ').trim()); });
        else row(t);
        n.remove(); n = nx;
      }
    }
    window.KCSpecGroups = groups.filter(function (x) { return x.rows.length; });
  }
  D.readyState === 'loading' ? D.addEventListener('DOMContentLoaded', run) : run();
})();
