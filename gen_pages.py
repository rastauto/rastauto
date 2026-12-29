#!/usr/bin/env python3
"""Generates a separate page for every car on sale: /automobiliai/<marke-modelis-metai>/
Run after every change to cars.js (the daily sync runs it automatically):
    python3 gen_pages.py
Writes automobiliai/*/index.html, puslapiai.js (id -> slug) and sitemap.xml.
Prices: kainos.js overrides cars.js (the page also re-applies kainos.js in the browser)."""
import json, re, os, shutil, html, unicodedata, datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = 'https://rastauto.lt'
IMG = 'https://autoplius-img.dgn.lt/'
esc = lambda s: html.escape(str(s if s is not None else ''), quote=True)


def read_js_array(fn):
    s = open(os.path.join(ROOT, fn), encoding='utf-8').read()
    return json.loads(s[s.index('['):s.rindex(']') + 1])


def read_prices():
    try:
        s = open(os.path.join(ROOT, 'kainos.js'), encoding='utf-8').read()
    except FileNotFoundError:
        return {}
    return {k: int(v) for k, v in re.findall(r'"(\d+)"\s*:\s*(\d+)', s)}


def slugify(t):
    t = unicodedata.normalize('NFKD', t.lower()).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-')


def fmt(n):
    return f'{n:,}'.replace(',', ' ')


def photo(c, i, size):
    return f"{IMG}ann_{size}_{c['ph'][i]}/{c['slug']}-{i}.jpg" if i < len(c.get('ph', [])) else ''


def main():
    cars = read_js_array('cars.js')
    prices = read_prices()
    tpl = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    out = os.path.join(ROOT, 'automobiliai')
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    pages, used = {}, set()
    today = datetime.date.today().isoformat()
    for c in cars:
        if c.get('sold'):
            continue
        p = c.get('params', {})
        year = (p.get('Pirma registracija') or '')[:4]
        slug = slugify(f"{c['name']} {year}")
        if slug in used:
            slug = f"{slug}-{c['id']}"
        used.add(slug)
        pages[c['id']] = slug
        price = prices.get(c['id'], c.get('price', 0))
        km = re.sub(r'\D', '', p.get('Rida', ''))
        eng = p.get('Variklis', '')
        cc = re.sub(r'\D', '', eng.split('cm')[0]) if 'cm' in eng else ''
        liters = f"{int(cc) / 1000:.1f} l" if cc else ''
        fuel, gear, body = p.get('Kuro tipas', ''), p.get('Pavarų dėžė', ''), p.get('Kėbulo tipas', '')
        name_y = f"{c['name']} {year}".strip()
        price_txt = f"{fmt(price)} €" if price > 1 else 'Kaina sutartinė'
        url = f"{SITE}/automobiliai/{slug}/"
        title = f"{name_y} – {price_txt} | RastAuto, Vilnius"
        bits = [x for x in [liters and f"{liters} {fuel.lower()}", km and f"rida {fmt(int(km))} km", gear.lower() and f"{gear.lower()} pavarų dėžė", body.lower()] if x]
        warr = 'motocikl' not in body.lower() and year.isdigit() and datetime.date.today().year - int(year) < 15 and (int(km) if km else 0) < 300000
        desc = (f"Parduodamas {name_y}: {', '.join(bits)}. Kaina {price_txt}. "
                f"Apžiūra Bukiškyje (Vilniaus r.), lizingas, keitimas" + (", garantija su Mango Insurance." if warr else "."))
        img = photo(c, 0, 2)
        brand = c['name'].split(' ')[0]
        ld = {"@context": "https://schema.org", "@type": "Car", "name": name_y, "url": url,
              "brand": {"@type": "Brand", "name": brand}, "model": c['name'][len(brand):].strip(),
              "image": [photo(c, i, 2) for i in range(min(5, len(c.get('ph', []))))],
              "description": desc}
        if year: ld["vehicleModelDate"] = year
        if km: ld["mileageFromOdometer"] = {"@type": "QuantitativeValue", "value": int(km), "unitCode": "KMT"}
        if fuel: ld["fuelType"] = fuel
        if gear: ld["vehicleTransmission"] = gear
        if body: ld["bodyType"] = body
        if p.get('Spalva'): ld["color"] = p['Spalva']
        if price > 1:
            ld["offers"] = {"@type": "Offer", "price": price, "priceCurrency": "EUR", "url": url,
                            "availability": "https://schema.org/InStock", "itemCondition": "https://schema.org/UsedCondition",
                            "seller": {"@type": "AutoDealer", "name": "RastAuto", "url": SITE + "/"}}
        bc = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "RastAuto", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Automobiliai", "item": SITE + "/#automobiliai"},
            {"@type": "ListItem", "position": 3, "name": name_y, "item": url}]}

        dr = (p.get('Varantieji ratai') or '').lower()
        drv = '4x4' if ('4' in dr or 'visi' in dr) else (f"{dr} varantieji ratai" if dr else '')
        moto = 'motocikl' in body.lower()
        sbits = [x for x in [liters and f"{liters} {fuel.lower()}".strip(), gear and f"{gear.lower()} pavarų dėžė", drv, km and f"rida {fmt(int(km))} km", p.get('Tech. apžiūra iki') and f"TA iki {p['Tech. apžiūra iki']}"] if x]
        summary = (f"RastAuto parduoda {name_y}" + (": " + ", ".join(sbits) + "." if sbits else ".") +
                   f" {'Motociklą' if moto else 'Automobilį'} galite apžiūrėti mūsų aikštelėje Sudervės g. 2G, Bukiškyje (Vilniaus r.), galimas lizingas per bet kurį Lietuvos banką ir jūsų {'transporto priemonės' if moto else 'automobilio'} keitimas." +
                   (" Šiam automobiliui galima įsigyti Mango Insurance garantiją." if warr else ""))
        h = tpl
        h = re.sub(r'<title>.*?</title>', f'<title>{esc(title)}</title>', h, count=1, flags=re.S)
        h = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{esc(desc)}">', h, count=1)
        h = h.replace('<link rel="canonical" href="https://rastauto.lt/">', f'<link rel="canonical" href="{url}">', 1)
        h = h.replace('<meta property="og:type" content="website">', '<meta property="og:type" content="product">', 1)
        h = re.sub(r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{esc(name_y)} – {esc(price_txt)}">', h, count=1)
        h = re.sub(r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{esc(desc)}">', h, count=1)
        h = h.replace('<meta property="og:url" content="https://rastauto.lt/">', f'<meta property="og:url" content="{url}">', 1)
        if img:
            h = h.replace('<meta property="og:image" content="https://rastauto.lt/hero.jpg">', f'<meta property="og:image" content="{esc(img)}">', 1)
        jl = json.dumps(ld, ensure_ascii=False).replace('</', '<\\/')
        jb = json.dumps(bc, ensure_ascii=False).replace('</', '<\\/')
        h = h.replace('</head>', f'<script type="application/ld+json">{jl}</script>\n<script type="application/ld+json">{jb}</script>\n<script>window.PRE={json.dumps({"id": c["id"], "vin": c.get("vin", ""), "n": name_y}, ensure_ascii=False)};</script>\n</head>', 1)
        h = h.replace('<body>', '<body class="det">', 1)
        # Static content (seen by Google and shown before the script runs); the script replaces it with the gallery view.
        rows = ''.join(f'<tr><td>{esc(k)}</td><td>{esc(v)}</td></tr>' for k, v in p.items())
        feats = ''.join(f'<div><h3>{esc(k)}</h3><ul>' + ''.join(f'<li>{esc(x)}</li>' for x in arr) + '</ul></div>' for k, arr in (c.get('features') or {}).items())
        static = (f'<a class="back" href="/#automobiliai">‹ Visi automobiliai</a>'
                  f'<div class="dgrid"><div class="gwrap">' + (f'<img src="{esc(photo(c, 0, 3))}" alt="{esc(name_y)}" style="width:100%;border-radius:12px">' if img else '') +
                  f'</div><div class="rest"><div class="sec"><h2>Aprašymas</h2><p class="sumline">{esc(summary)}</p><div class="desc">{esc(c.get("description", ""))}</div></div>'
                  f'<div class="sec"><h2>Įranga</h2><div class="feat">{feats}</div></div>'
                  f'<div class="sec"><h2>Techniniai duomenys</h2><table class="params"><tbody>{rows}</tbody></table></div></div>'
                  f'<aside class="panel"><div class="top"><h1>{esc(c["name"])}</h1><p class="sub">{esc(year)} · {esc(body)} · {esc(p.get("Spalva", ""))}</p></div>'
                  f'<div class="pr">{esc(price_txt)}</div><div class="acts"><a class="btn" href="tel:+37060488190">Skambinti +370 604 88190</a>'
                  f'<small>Apžiūra aikštelėje: Sudervės g. 2G, Bukiškis, Vilniaus r. Lizingas per bet kurį Lietuvos banką.</small></div></aside></div>')
        h = h.replace('<div class="wrap" id="dwrap"></div>', f'<div class="wrap" id="dwrap">{static}</div>', 1)
        assert 'window.PRE' in h and static in h, c['id']
        d = os.path.join(out, slug)
        os.makedirs(d)
        open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(h)

    open(os.path.join(ROOT, 'puslapiai.js'), 'w', encoding='utf-8').write(
        '// Sugeneruota gen_pages.py – nekeisti ranka.\nwindow.PAGES=' + json.dumps(pages, ensure_ascii=False, indent=0) + ';\n')
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
          f' <url><loc>{SITE}/</loc><lastmod>{today}</lastmod><changefreq>daily</changefreq><priority>1.0</priority></url>']
    sm += [f' <url><loc>{SITE}/automobiliai/{s}/</loc><lastmod>{today}</lastmod><changefreq>weekly</changefreq><priority>0.8</priority></url>' for s in pages.values()]
    sm.append('</urlset>')
    open(os.path.join(ROOT, 'sitemap.xml'), 'w', encoding='utf-8').write('\n'.join(sm) + '\n')
    print(f'{len(pages)} puslapiai sugeneruoti')


if __name__ == '__main__':
    main()
