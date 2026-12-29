() => {
  // Author: Alexe Dacurro
  const clean = (s) => (s || '').replace(/ /g, ' ').replace(/[ \t]+/g, ' ').replace(/\s*\n\s*/g, '\n').trim();
  const txt = (e) => (e ? e.textContent.replace(/\s+/g, ' ').trim() : '');
  const body = document.body.innerText;

  // Label/value rows in the top info table ("21st Part Number:", "Manufacturer:", ...)
  const info = {};
  document.querySelectorAll('td').forEach((td) => {
    const label = txt(td);
    if (/:$/.test(label) && label.length < 40 && td.nextElementSibling) {
      const val = txt(td.nextElementSibling);
      if (val && val.length < 200 && !(label in info)) info[label.replace(/:$/, '')] = val;
    }
  });

  const mfrPnEarly = info["Manufacturer's PN"] || '';
  const title = (() => {
    const cands = [...document.querySelectorAll('td, p, h1, h2, b, font')]
      .filter((e) => !e.closest('.product-details-table'))
      .map(txt).filter((t) => / \| /.test(t) && t.length < 220 && !/Specs:|Features:|Overview:|Part Number/.test(t));
    const withPn = mfrPnEarly ? cands.filter((t) => t.includes(mfrPnEarly)) : [];
    return (withPn.length ? withPn : cands).sort((a, b) => a.length - b.length)[0] || '';
  })();

  const grab = (re) => { const m = body.match(re); return m ? m[1].trim() : ''; };
  const enlarge = [...document.querySelectorAll('a')].map((a) => a.getAttribute('href') || '').find((h) => /openit\(/.test(h)) || '';
  const imgPath = (enlarge.match(/openit\('([^']+)'\)/) || [])[1] || '';
  const thumb = [...document.images].map((i) => i.getAttribute('src') || '').find((s) => /wce\//.test(s)) || '';
  const abs = (p) => (p ? new URL(p, location.origin + '/').href : '');

  // Text with one line per <br>, list item, paragraph or bold heading (works on hidden tabs too)
  const lines = (node) => {
    const c = node.cloneNode(true);
    c.querySelectorAll('br').forEach((b) => b.replaceWith('\n'));
    c.querySelectorAll('li, p, div, h1, h2, h3, h4, b, strong, tr').forEach((e) => { e.before('\n'); e.after('\n'); });
    return clean(c.textContent.replace(/[ \t]*\n[ \t]*/g, '\n').replace(/\n{2,}/g, '\n'));
  };
  const section = (id) => {
    const el = document.getElementById(id);
    if (!el) return { html: '', text: '' };
    const c = el.cloneNode(true);
    c.querySelectorAll('h2').forEach((h) => { if (/^(Specs|Features|Overview|Review):?$/i.test(txt(h))) h.remove(); });
    return { html: c.innerHTML.trim(), text: lines(c) };
  };
  const specs = section('Specs'), features = section('Features'), overview = section('Overview');
  const ovEl = document.getElementById('Overview');
  const bullets = ovEl ? [...ovEl.querySelectorAll('li')].map(txt).filter(Boolean) : [];
  const featBullets = (() => {
    const f = document.getElementById('Features');
    if (!f) return [];
    const li = [...f.querySelectorAll('li')].map(txt).filter(Boolean);
    if (li.length) return li;
    return [...f.querySelectorAll('b, strong')].map(txt).filter((t) => t.length > 3 && t.length < 120);
  })();
  const paras = ovEl ? [...ovEl.querySelectorAll('p')].map(txt).filter((t) => t.length > 40) : [];

  // Prices only appear after sign-in. Keep every "$" amount with the words in front of it.
  const priceLines = body.split('\n').map((l) => l.trim()).filter((l) => /\$\s?[\d,]+(\.\d{2})?/.test(l) && l.length < 120);
  const loggedIn = !/Log in to see pricing/i.test(body);

  return {
    url: location.href,
    title,
    part21: info['21st Part Number'] || grab(/21st Part Number:\s*(\S+)/),
    manufacturer: info['Manufacturer'] || grab(/Manufacturer:\s*([^\n]+)/),
    mfr_pn: info["Manufacturer's PN"] || grab(/Manufacturer's PN:\s*(\S+)/),
    ship_weight: grab(/Shipping Weight:\s*([\d.]+)\s*Lbs/i),
    dimensions: grab(/Dimensions:\s*([^\n]+)/),
    image: abs(imgPath),
    thumbnail: abs(thumb),
    brand_url: (body.match(/^(?:https?:\/\/)?www\.[^\s]+/m) || [''])[0],
    specs_text: specs.text,
    features_text: features.text,
    features_html: features.html,
    overview_text: overview.text,
    overview_html: overview.html,
    overview_paragraphs: paras,
    overview_bullets: bullets,
    feature_bullets: featBullets,
    price_lines: priceLines,
    logged_in: loggedIn,
  };
}
