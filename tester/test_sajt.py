"""Automatiska funktionstester för sajten (pytest + Playwright).

    python -m pytest tester/ -q

Startar en lokal webbserver för Webbsida-mappen och öppnar sidorna i en riktig webbläsare (Chromium),
i datorbredd och mobilbredd. Siffrorna på sidorna jämförs med siffror som räknas fram i Python direkt från datan.
"""
import json, os, re

import pytest
from playwright.sync_api import expect

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIDOR = ["index.html", "avsnitt/index.html", "gruvkartan/index.html", "amoc/index.html", "klimatmodeller/index.html"]
SIDOR = [s for s in SIDOR if os.path.exists(os.path.join(W, s))]
VYER = {"dator": {"width": 1366, "height": 800}, "mobil": {"width": 375, "height": 760}}
PLANERAD = {"bygg", "klar", "konc", "overkl", "avslag", "ansokt", "tidig"}
# Sidvikt per sida (allt som laddas, inkl. typsnitt och bilder). Höj medvetet om det behövs.
MAX_KB = {"index.html": 800, "avsnitt/index.html": 800, "gruvkartan/index.html": 800, "amoc/index.html": 700, "klimatmodeller/index.html": 700}


def las(p):
    return json.load(open(os.path.join(W, p), encoding="utf-8"))


def oppna(webblasare, url, vy="dator"):
    ctx = webblasare.new_context(viewport=VYER[vy])
    page = ctx.new_page()
    fel = []
    page.on("console", lambda m: m.type == "error" and fel.append(m.text))
    page.on("pageerror", lambda e: fel.append(str(e)))
    page.goto(url, wait_until="networkidle")
    return page, fel


# ---------- alla sidor ----------
@pytest.mark.parametrize("vy", VYER)
@pytest.mark.parametrize("sida", SIDOR)
def test_sidan_laddar_utan_fel(bas, webblasare, sida, vy):
    page, fel = oppna(webblasare, bas + sida, vy)
    assert not fel, f"JavaScript-fel: {fel}"
    assert page.title(), "saknar titel"
    assert page.locator("h1, h2").count() >= 1
    # ingen sidledsscroll
    bredd = page.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
    assert bredd[0] <= bredd[1] + 1, f"sidan är bredare än fönstret: {bredd}"
    # alla bilder laddade och har alt-text
    trasiga = page.evaluate("[...document.images].filter(i => !i.complete || i.naturalWidth === 0).map(i => i.src)")
    assert not trasiga, f"bilder som inte laddar: {trasiga}"
    utan_alt = page.evaluate("[...document.images].filter(i => !i.hasAttribute('alt')).map(i => i.src)")
    assert not utan_alt, f"bilder utan alt: {utan_alt}"
    # menyn finns och rätt flik är markerad
    assert page.locator("nav.site-nav a[aria-current=page]").count() == 1
    page.context.close()


@pytest.mark.parametrize("sida", SIDOR)
def test_alla_interna_lankar_fungerar(bas, webblasare, sida):
    page, _ = oppna(webblasare, bas + sida)
    hrefs = page.evaluate("[...document.querySelectorAll('a[href]')].map(a => a.href)")
    for h in sorted({h.split('#')[0] for h in hrefs if h.startswith(bas)}):
        r = page.request.get(h)
        assert r.ok, f"{h} gav {r.status}"
    # ankarlänkar inom sidan pekar på något som finns
    saknas = page.evaluate("""[...document.querySelectorAll('a[href^="#"]')].map(a => a.getAttribute('href').slice(1))
        .filter(id => id && !id.startsWith('p=') && !['oversikt','projekt','arne','processen','om'].includes(id) && !document.getElementById(id))""")
    assert not saknas, f"ankare som saknas: {saknas}"
    page.context.close()


@pytest.mark.parametrize("sida", SIDOR)
def test_sidvikt(bas, webblasare, sida):
    ctx = webblasare.new_context(viewport=VYER["dator"])
    page = ctx.new_page()
    storlek = []
    page.on("response", lambda r: storlek.append(len(r.body()) if r.ok else 0))
    page.goto(bas + sida, wait_until="networkidle")
    kb = sum(storlek) / 1024
    assert kb <= MAX_KB[sida], f"{sida} laddar {kb:.0f} kB, gränsen är {MAX_KB[sida]} kB"
    ctx.close()


def test_temaknappen_byter_och_minns(bas, webblasare):
    page, _ = oppna(webblasare, bas + "index.html")
    knapp = page.locator("#theme-btn")
    knapp.click(); assert page.evaluate("document.documentElement.dataset.theme") == "light"
    knapp.click(); assert page.evaluate("document.documentElement.dataset.theme") == "dark"
    page.goto(bas + "amoc/index.html")
    assert page.evaluate("document.documentElement.dataset.theme") == "dark", "temat följer inte med till nästa sida"
    page.locator("#theme-btn").click()
    assert page.evaluate("document.documentElement.dataset.theme") is None
    page.context.close()


# ---------- startsidan ----------
def test_startsidan_har_lankar_ovanfor_vecket(bas, webblasare):
    ctx = webblasare.new_context(viewport={"width": 1280, "height": 720})
    page = ctx.new_page(); page.goto(bas + "index.html")
    lankar = page.locator("nav.go a")
    assert lankar.count() >= 3
    for i in range(lankar.count()):
        box = lankar.nth(i).bounding_box()
        assert box and box["y"] < 720, f"länk {i} hamnar under skärmkanten"
    ctx.close()


# ---------- avsnitt ----------
def test_avsnitten_visas(bas, webblasare):
    """Bild och rubrik leder till YouTube, knapparna 'Se på YouTube' och 'Lyssna på avsnittet' finns när länkarna finns (U15)."""
    inn = las("innehall/avsnitt.json"); A, podd = inn["avsnitt"], inn.get("podd", {})
    page, _ = oppna(webblasare, bas + "avsnitt/index.html")
    expect(page.locator("article.ep")).to_have_count(len(A))
    for a in A:
        kort, yt = page.locator(f"#avsnitt-{a['nr']}"), a["lankar"].get("youtube")
        ljud = a["lankar"].get("podbean") or a["lankar"].get("spotify") or a["lankar"].get("apple") or podd.get("alla")
        if yt:
            assert kort.locator("a.bild").get_attribute("href") == yt, f"avsnitt {a['nr']}: bilden leder inte till YouTube"
            assert kort.locator("h3 a").get_attribute("href") == yt, f"avsnitt {a['nr']}: rubriken leder inte till YouTube"
        expect(kort.locator("a.bild")).to_have_count(1 if yt else 0)
        expect(kort.locator(".links .btn")).to_have_count(bool(yt) + bool(ljud))
    expect(page.locator(".lyssna ul.podd a")).to_have_count(sum(1 for k, u in podd.items() if u))
    page.context.close()


# ---------- Gruvkartan: siffrorna på sidan ska stämma med datan ----------
def test_gruvkartan_siffror_stammer(bas, webblasare):
    D = las("gruvkartan/data.json"); P = D["platser"]
    page, _ = oppna(webblasare, bas + "gruvkartan/index.html")
    tal = [int(re.sub(r"\D", "", t)) for t in page.locator("#facts b").all_inner_texts()]
    assert tal[0] == len(P)
    assert tal[1] == sum(p["fas"] == "drift" for p in P)
    assert tal[2] == sum(p["fas"] in PLANERAD for p in P)
    assert tal[3] == D["antal_koncessioner"]
    # staplarna per fas summerar till antalet platser
    staplar = [int(t) for t in page.locator("#phasebars .v").all_inner_texts()]
    assert sum(staplar) == len(P)
    page.context.close()


def test_gruvkartan_filter_och_sok(bas, webblasare):
    P = las("gruvkartan/data.json")["platser"]
    page, _ = oppna(webblasare, bas + "gruvkartan/index.html#projekt")
    page.select_option("#f-fas", "drift")
    expect(page.locator("#count")).to_contain_text(f"{sum(p['fas'] == 'drift' for p in P)} av")
    page.click("#reset")
    page.fill("#f-q", "Aitik")
    expect(page.locator(".card h3").first).to_contain_text("Aitik")
    page.click("#reset")
    page.check("#f-arne")
    arne = sum(1 for p in P if p.get("arne"))
    expect(page.locator("#count")).to_contain_text(f"{arne} av")
    page.context.close()


def test_gruvkartan_faktarutorna_visar_vilka(bas, webblasare):
    """Varje siffra i faktarutorna går att klicka på och visar exakt de platser (eller koncessioner) som siffran räknar."""
    D = las("gruvkartan/data.json"); P = D["platser"]; A = [p for p in P if p.get("arne")]
    vant = {"#facts": [(len(P), None), (sum(p["fas"] == "drift" for p in P), None), (sum(p["fas"] in PLANERAD for p in P), None),
                       (sum(1 for p in P if p["koncessioner"]), D["antal_koncessioner"])],
            "#afacts": [(len(A), None), (sum(p["fas"] == "bygg" for p in A), None), (sum(p["fas"] == "klar" for p in A), None),
                        (sum(p["fas"] in ("konc", "overkl") for p in A), None)]}
    assert D["antal_koncessioner"] == sum(len(p["koncessioner"]) for p in P), "registrets antal ska vara summan av platsernas koncessioner"
    page, fel = oppna(webblasare, bas + "gruvkartan/index.html")
    for box, rader in vant.items():
        for i, (platser, konc) in enumerate(rader):
            page.goto(bas + f"gruvkartan/index.html#{'arne' if box == '#afacts' else 'oversikt'}")
            page.locator(f"{box} button.fact").nth(i).click()
            expect(page).to_have_url(re.compile("#projekt$"))
            expect(page.locator("#count")).to_contain_text(f"{platser} av {len(P)} platser")
            if konc:
                expect(page.locator("#count")).to_contain_text(f"{konc} koncessioner")
    assert not fel, fel
    page.context.close()


def test_gruvkartan_gruvans_steg(bas, webblasare):
    """Översikten 'Gruvans sju steg': sju steg, ett kort per steg med källa, och stegraden byter inte flik."""
    page, fel = oppna(webblasare, bas + "gruvkartan/index.html#processen")
    expect(page.locator("#gang a.gs")).to_have_count(7)
    expect(page.locator("#gkort article")).to_have_count(7)
    for i in range(7):
        assert page.locator("#gkort article").nth(i).locator(".src a").count() >= 1, f"steg {i + 1} saknar källa"
    page.locator("#gang a.gs").nth(2).click()
    expect(page.locator("#v-processen")).to_be_visible()
    expect(page.locator("#gs-koncession")).to_be_in_viewport()
    # kartvyn länkar till processen
    page.goto(bas + "gruvkartan/index.html#oversikt")
    page.locator('a[href="#processen"]', has_text="Så går det till").click()
    expect(page.locator("#v-processen")).to_be_visible()
    assert not fel, fel
    page.context.close()


def test_gruvkartan_arnes_lista_ar_28(bas, webblasare):
    page, _ = oppna(webblasare, bas + "gruvkartan/index.html#arne")
    assert page.locator("#afacts b").first.inner_text().strip() == "28"
    page.context.close()


def test_gruvkartan_djuplank(bas, webblasare):
    page, fel = oppna(webblasare, bas + "gruvkartan/index.html#p=aitik")
    expect(page.locator("#c-aitik")).to_be_visible()
    assert not fel
    page.context.close()


# ---------- AMOC ----------
def test_amoc_studier_och_filter(bas, webblasare):
    S = las("amoc/studier.json")["studier"]
    page, _ = oppna(webblasare, bas + "amoc/index.html")
    expect(page.locator("article.study")).to_have_count(len(S))
    page.click("#controls button[data-f=modell]")
    expect(page.locator("article.study")).to_have_count(sum(s["typ"] == "modell" for s in S))
    if any(s.get("ny") for s in S):
        page.click("#controls button[data-f=ny]")
        expect(page.locator("article.study")).to_have_count(sum(1 for s in S if s.get("ny")))
    # alla källhänvisningar i lägesbilden leder till en studie
    page.click("#controls button[data-f=alla]")
    for href in page.locator("#lagebild .refs a").evaluate_all("as => as.map(a => a.getAttribute('href'))"):
        assert page.locator(href).count() == 1, f"lägesbilden hänvisar till {href} som saknas"
    page.context.close()


# ---------- Klimatmodellerna ----------
@pytest.mark.skipif(not os.path.exists(os.path.join(W, "klimatmodeller/index.html")), reason="sidan är inte byggd än")
def test_klimatmodeller_tabell_och_studier(bas, webblasare):
    C = las("klimatmodeller/cmip7.json"); T = las("klimatmodeller/tipmip_ipcc.json")
    page, _ = oppna(webblasare, bas + "klimatmodeller/index.html")
    expect(page.locator("#utable tbody tr")).to_have_count(len(C.get("anvandare", [])))
    expect(page.locator("#slist article.study")).to_have_count(len(C.get("studier", [])) + len(T.get("studier", [])))
    summa = sum(int(t) for t in page.locator("#counts b").all_inner_texts())
    assert summa == len(C.get("anvandare", []))
    page.context.close()


def test_klimatdiagrammet_stammer_med_datan(bas, webblasare):
    """Etiketterna i diagrammet ska visa samma värden som scenarier.json, med °C på y-axeln."""
    if not os.path.exists(os.path.join(W, "klimatmodeller/index.html")): return
    D = las("klimatmodeller/scenarier.json")
    for vy in ("dator", "mobil"):
        page, fel = oppna(webblasare, bas + "klimatmodeller/index.html", vy)
        assert not fel
        for sc in D["scenarier"]:
            txt = page.locator(f'#chart text.lbl[data-kod="{sc["kod"]}"]').text_content()
            assert f'{sc["ar2100"]:.1f}'.replace(".", ",") + " °C" in txt and sc["namn"] in txt, txt
        assert page.locator("#chart path[stroke-width='2.2']").count() == 7
        assert page.locator("#chart text", has_text="+2 °C").count() == 1
        # etiketterna får inte gå utanför diagrammets kant
        b = page.evaluate("""(() => { const s = document.querySelector('#chart svg').getBoundingClientRect();
          return [...document.querySelectorAll('#chart text')].filter(t => t.getBoundingClientRect().right > s.right + 1).map(t => t.textContent) })()""")
        assert not b, f"text utanför diagrammet: {b}"
        page.context.close()


# ---------- bilder och diagram skalar på mobil ----------
@pytest.mark.parametrize("bredd", [320, 375, 414])
@pytest.mark.parametrize("sida", SIDOR)
def test_bilder_skalar_pa_mobil(bas, webblasare, sida, bredd):
    """Alla bilder, svg-grafik och diagram ska få plats i skärmbredden, och texten i dem ska gå att läsa."""
    ctx = webblasare.new_context(viewport={"width": bredd, "height": 760})
    page = ctx.new_page(); page.goto(bas + sida, wait_until="networkidle")
    page.wait_for_timeout(300)  # diagrammen ritas om efter ResizeObserver
    fel = page.evaluate("""(() => {
      const W = window.innerWidth, ut = [];
      const namn = e => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (e.closest('[id]') ? ' i #' + e.closest('[id]').id : '');
      for (const e of document.querySelectorAll('img, svg, canvas, video, iframe')) {
        if (e.parentElement && e.parentElement.closest('svg')) continue;
        const r = e.getBoundingClientRect();
        if (r.width < 40 || getComputedStyle(e).display === 'none') continue;   // ikoner och dolda
        if (r.right > W + 1 || r.left < -1) ut.push(`${namn(e)} går utanför skärmen (${Math.round(r.left)}–${Math.round(r.right)} av ${W})`);
        if (e.tagName === 'svg') {
          for (const t of e.querySelectorAll('text')) {
            if (!t.textContent.trim() || t.closest('[display=none]')) continue;
            const tr = t.getBoundingClientRect();
            if (tr.width === 0) continue;
            if (tr.right > W + 1 || tr.left < -1) ut.push(`text "${t.textContent.trim()}" i ${namn(e)} går utanför skärmen`);
            if (tr.height < 9) ut.push(`text "${t.textContent.trim()}" i ${namn(e)} är för liten (${tr.height.toFixed(1)} px)`);
          }
        }
      }
      return ut;
    })()""")
    assert not fel, "\n".join(fel)
    ctx.close()
