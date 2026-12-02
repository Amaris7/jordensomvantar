"""Regressionstester: varje test motsvarar ett fel som faktiskt har hänt på sajten tidigare.
Se kontroller/REGLER.md. Lägg till ett nytt test här varje gång ett nytt fel hittas.
"""
import json, os

from playwright.sync_api import expect

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
las = lambda p: json.load(open(os.path.join(W, p), encoding="utf-8"))


def oppna(webblasare, url, w=1366, h=800):
    page = webblasare.new_context(viewport={"width": w, "height": h}).new_page()
    page.goto(url, wait_until="networkidle")
    return page


def test_U1_bara_en_flik_syns_at_gangen(bas, webblasare):
    """[hidden] dolde inte flikarna i Gruvkartan, så alla vyer syntes samtidigt."""
    page = oppna(webblasare, bas + "gruvkartan/index.html")
    for vy in ["oversikt", "projekt", "arne", "processen", "om"]:
        page.evaluate(f"location.hash = '{vy}'")
        page.wait_for_timeout(100)
        synliga = page.evaluate("[...document.querySelectorAll('section.view')].filter(s => s.offsetParent !== null).map(s => s.id)")
        assert synliga == [f"v-{vy}"], f"#{vy}: synliga vyer {synliga}"
    page.context.close()


def test_U2_hela_sverige_syns_pa_kartan(bas, webblasare):
    """Kartans ram klippte bort norra Sverige. Alla punkter ska ligga inom kartans synliga yta."""
    page = oppna(webblasare, bas + "gruvkartan/index.html")
    utanfor = page.evaluate("""(() => { const svg = document.getElementById('map-ov'); const vb = svg.viewBox.baseVal;
      return [...svg.querySelectorAll('circle.dot')].filter(c => { const x = +c.getAttribute('cx'), y = +c.getAttribute('cy');
        return x < vb.x || y < vb.y || x > vb.x + vb.width || y > vb.y + vb.height }).map(c => c.dataset.id) })()""")
    assert not utanfor, f"punkter utanför kartan: {utanfor}"
    page.context.close()


def test_U3_inga_dubbla_handelser(bas, webblasare):
    """Kommande händelser visades två gånger i listan 'Att hålla koll på'."""
    page = oppna(webblasare, bas + "gruvkartan/index.html")
    for lista in ("#events", "#upcoming"):
        rader = page.locator(f"{lista} li").all_inner_texts()
        assert len(rader) == len(set(rader)), f"dubbletter i {lista}"
    page.context.close()


def test_U4_arnes_tabell_har_alla_projekt(bas, webblasare):
    """Grafen G12 visade 26 av bokens 28 projekt, och fliken visade 29. Tabellen ska ha en rad per plats i listan och summan 28."""
    P = las("gruvkartan/data.json")["platser"]
    page = oppna(webblasare, bas + "gruvkartan/index.html#arne")
    rader = page.locator("#atable tbody tr:not(.grp)").count()
    assert rader == sum(1 for p in P if p.get("arne"))
    assert page.locator("#afacts b").first.inner_text().strip() == "28"
    page.context.close()


def test_U5_mobil_ingen_sidledsscroll_med_langa_ord(bas, webblasare):
    """Ordet 'bearbetningskoncessioner' gjorde Gruvkartan 8 px för bred på mobil. Testa smalaste vanliga mobilen (320 px)."""
    for sida in ["index.html", "avsnitt/index.html", "gruvkartan/index.html", "amoc/index.html", "klimatmodeller/index.html"]:
        if not os.path.exists(os.path.join(W, sida)): continue
        page = oppna(webblasare, bas + sida, 320, 640)
        b = page.evaluate("[document.documentElement.scrollWidth, innerWidth]")
        assert b[0] <= b[1] + 1, f"{sida} är {b[0] - b[1]} px för bred vid 320 px"
        page.context.close()


def test_U6_preprints_ar_markta(bas, webblasare):
    """Preprints ska synas som ej referentgranskade (TIPMIP-översikten och havsprotokollet var omärkta)."""
    if not os.path.exists(os.path.join(W, "klimatmodeller/index.html")): return
    S = las("klimatmodeller/tipmip_ipcc.json")["studier"] + las("klimatmodeller/cmip7.json")["studier"]
    page = oppna(webblasare, bas + "klimatmodeller/index.html")
    for s in S:
        if s.get("typ") == "preprint":
            expect(page.locator(f"#{s['id']} .chip.warn")).to_contain_text("Preprint")
    page.context.close()


def test_U7_startsidans_bild_fyller_bredden(bas, webblasare):
    """Startbilden skalade inte upp på breda skärmar. Bilden ska nå högerkanten och vara minst 45 % av bredden."""
    for w in (1280, 1920, 2560):
        page = oppna(webblasare, bas + "index.html", w, 1000)
        box = page.locator(".hero .art img").bounding_box()
        assert box["x"] + box["width"] >= w - 2, f"{w}px: bilden slutar vid {box['x'] + box['width']:.0f}"
        assert box["width"] >= 0.45 * w, f"{w}px: bilden är bara {box['width']:.0f} px bred"
        page.context.close()


def test_U8_temaknappen_har_namn_som_matchar_texten(bas, webblasare):
    """Skärmläsarnamnet 'Färgtema' matchade inte den synliga texten 'Auto' (axe: label-content-name-mismatch)."""
    page = oppna(webblasare, bas + "index.html")
    b = page.locator("#theme-btn")
    assert page.locator("#theme-lbl").inner_text() in b.get_attribute("aria-label")
    b.click()
    assert page.locator("#theme-lbl").inner_text() in b.get_attribute("aria-label")
    page.context.close()


def test_U9_diagrammen_ritas(bas, webblasare):
    """AMOC-diagrammets skript hamnade i stilmallen och ritades aldrig – utan något JavaScript-fel.
    Varje diagram ska ha axeltext, linjer och bildtext, och inget får gå utanför diagrammets kant."""
    for sida, minst_linjer in (("amoc/index.html", 3), ("klimatmodeller/index.html", 8)):
        if not os.path.exists(os.path.join(W, sida)): continue
        for w, h in ((1366, 900), (375, 800)):
            page = oppna(webblasare, bas + sida, w, h)
            assert page.locator("#chart svg text").count() >= 8, f"{sida} {w}px: diagrammet ritades inte"
            assert page.locator("#chart svg path").count() >= minst_linjer
            assert len(page.locator("#chart-cap").inner_text()) > 40, f"{sida}: bildtexten saknas"
            ut = page.evaluate("""(() => { const s = document.querySelector('#chart svg').getBoundingClientRect();
              return [...document.querySelectorAll('#chart svg text')].filter(t => { const r = t.getBoundingClientRect(); return r.right > s.right + 1 || r.left < s.left - 1 }).map(t => t.textContent) })()""")
            assert not ut, f"{sida} {w}px: text utanför diagrammet: {ut}"
            page.context.close()


def test_U10_amoc_diagrammet_visar_datans_siffror(bas, webblasare):
    """Siffrorna i diagrammets text ska komma från datan, inte skrivas för hand (G3/G12 i avsnitt 3)."""
    R = las("amoc/rapid.json")
    page = oppna(webblasare, bas + "amoc/index.html")
    t = page.locator("#trendtext").text_content()
    assert f"{R['trend_sv_per_decennium']:.1f}".replace(".", ",").replace("-", "−") in t, t
    assert f"{R['medel']:.1f}".replace(".", ",") in page.locator("#chart-cap").inner_text()
    page.context.close()


BREDDER = [320, 375, 414, 600, 700, 760, 761, 820, 900, 901, 1024, 1280, 1366]


def test_U11_inga_flikrader_som_kraver_sidledsscroll(bas, webblasare):
    """Menyn och Gruvkartans flikar gick bara att se genom att skrolla i sidled på mobil, vilket inte var tydligt.
    Ingen synlig meny eller flikrad får vara bredare än sin yta, i någon bredd."""
    for sida in ["index.html", "gruvkartan/index.html", "amoc/index.html"]:
        for w in BREDDER:
            page = oppna(webblasare, bas + sida, w, 760)
            fel = page.evaluate("""[...document.querySelectorAll('nav')].filter(n => n.offsetParent !== null)
              .filter(n => n.scrollWidth > n.clientWidth + 1 || n.getBoundingClientRect().right > innerWidth + 1)
              .map(n => n.getAttribute('aria-label') + ': ' + n.scrollWidth + ' > ' + n.clientWidth)""")
            assert not fel, f"{sida} i bredd {w}: {fel}"
            page.context.close()


def test_U11_menyknappen_visar_alla_sidor(bas, webblasare):
    """På mobil ligger sidorna bakom en menyknapp. Den ska öppna och stänga, och alla länkar ska synas när den är öppen."""
    page = oppna(webblasare, bas + "amoc/index.html", 375, 760)
    knapp = page.locator("#menu-btn")
    expect(knapp).to_be_visible()
    lankar = page.locator("nav.site-nav a")
    expect(lankar.first).to_be_hidden()
    knapp.click()
    expect(knapp).to_have_attribute("aria-expanded", "true")
    for i in range(lankar.count()):
        expect(lankar.nth(i)).to_be_visible()
    page.keyboard.press("Escape")
    expect(knapp).to_have_attribute("aria-expanded", "false")
    expect(lankar.first).to_be_hidden()
    knapp.click(); page.locator("nav.site-nav a[data-nav=gruvkartan]").click()
    page.wait_for_url("**/gruvkartan/index.html")
    # på dator syns länkarna direkt och knappen är dold
    page2 = oppna(webblasare, bas + "amoc/index.html", 1366, 800)
    expect(page2.locator("#menu-btn")).to_be_hidden()
    expect(page2.locator("nav.site-nav a").first).to_be_visible()
    page.context.close(); page2.context.close()


def test_U11_gruvkartans_flikvaljare(bas, webblasare):
    """På mobil visar Gruvkartan aktuell flik i en knapp som fäller ut de andra flikarna."""
    page = oppna(webblasare, bas + "gruvkartan/index.html", 375, 760)
    knapp = page.locator("#tab-btn")
    expect(knapp).to_contain_text("Översikt")
    expect(page.locator("#gk-tabs a").first).to_be_hidden()
    knapp.click()
    page.locator("#gk-tabs a[href='#arne']").click()
    expect(page.locator("#v-arne")).to_be_visible()
    expect(knapp).to_contain_text("Arne Müllers 28")
    expect(knapp).to_have_attribute("aria-expanded", "false")
    page.context.close()


def test_U12_alla_forkortningar_pa_klimatmodeller_forklaras(bas, webblasare):
    """Många förkortningar (DECK, ESGF, AFT, MAGICC …) förklarades inte (påpekat av Samira).
    Varje förkortning i löptexten ska finnas i sidans ordlista, och förklaringen ska gå att öppna."""
    page = oppna(webblasare, bas + "klimatmodeller/index.html")
    page.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)")
    saknas = page.evaluate(r"""() => { const keys = ORD.map(o => o[0]); const ok = new Set(["EU", "USA", "UK", "CO2", "TipMIP", "VI", "ESMs", "EC"]);
      const tw = document.createTreeWalker(document.querySelector("main"), NodeFilter.SHOW_TEXT, {acceptNode: n => n.parentElement.closest("a, script, style, svg, td[data-l='Modell'], .who, .src2, .ttl, .ordlista, .sc") ? 2 : 1});
      const ut = new Set(); while (tw.nextNode()) for (const m of tw.currentNode.nodeValue.matchAll(/(?<![A-Za-z0-9ÅÄÖåäö-])([A-Z][A-Za-z]*[A-Z][A-Za-z0-9]*(?:-[A-Z][A-Z]*)?)(?![a-zåäö])/g)) {
        const k = m[1]; if (ok.has(k) || keys.some(x => k === x || (k.startsWith(x) && /^[0-9-]/.test(k.slice(x.length))))) continue; ut.add(k) }
      return [...ut] }""")
    assert not saknas, f"förkortningar utan förklaring i ordlistan: {saknas}"
    # förklaringen öppnas vid tryck och stängs med Esc
    a = page.locator("main abbr.ord").first
    a.click()
    expect(page.locator("#ordtip")).to_be_visible()
    expect(page.locator("#ordtip")).to_contain_text(a.inner_text())
    page.keyboard.press("Escape")
    expect(page.locator("#ordtip")).to_be_hidden()
    # varje länk i ordlistan till en studie på sidan pekar på en studie som finns
    for href in page.evaluate("[...document.querySelectorAll('#ordlista-dl a[href^=\"#\"]')].map(a => a.getAttribute('href'))"):
        assert page.locator(href).count() == 1, f"ordlistan länkar till {href} som saknas"
    page.context.close()


def test_U12_oversikten_visar_alla_spar_med_kallor(bas, webblasare):
    """Översikten 'Hur långt har de kommit?' ritas från oversikt.json: rätt antal steg per spår och en källa per steg."""
    O = las("klimatmodeller/oversikt.json")
    page = oppna(webblasare, bas + "klimatmodeller/index.html")
    spar = page.locator("#spar article.spar")
    expect(spar).to_have_count(len(O["spar"]))
    for i, sp in enumerate(O["spar"]):
        expect(spar.nth(i).locator("ol.steg li")).to_have_count(len(sp["steg"]))
        expect(spar.nth(i).locator("ol.steg li.klar")).to_have_count(sum(x["status"] == "klar" for x in sp["steg"]))
        assert spar.nth(i).locator("details dd a").count() == len(sp["steg"])
    expect(page.locator("#fl-lista li:not(.utan)")).to_have_count(len(O["framat"]))
    for w in (375, 1366):
        page.set_viewport_size({"width": w, "height": 800}); page.wait_for_timeout(400)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"{w}px: sidan blev bredare än skärmen"
    page.context.close()


def test_U13_sidan_krymper_nar_fonstret_blir_smalare(bas, webblasare):
    """Diagrammen överst på AMOC och Klimatmodellerna höll kvar sin bredd när fönstret gick från dator- till mobilbredd
    (till exempel när en surfplatta vrids), så sidan blev bredare än skärmen."""
    for sida in ["index.html", "avsnitt/index.html", "gruvkartan/index.html", "amoc/index.html", "klimatmodeller/index.html"]:
        page = oppna(webblasare, bas + sida)
        page.set_viewport_size({"width": 375, "height": 800}); page.wait_for_timeout(500)
        over = page.evaluate("document.documentElement.scrollWidth - innerWidth")
        assert over <= 1, f"{sida}: {over}px bredare än skärmen efter att fönstret krympt"
        page.context.close()


def test_U14_sverigekartan_har_ratt_form(bas, webblasare):
    """Kartan ritades med en enkel platt projektion: Norrbotten blev för brett och Götaland för smalt (påpekat av Samira).
    Nu SWEREF 99 TM. Avstånden mellan städerna på kartan ska stå i samma proportion som de verkliga avstånden."""
    import math
    STAD = {"Kiruna": (67.856, 20.225), "Luleå": (65.584, 22.155), "Östersund": (63.179, 14.636),
            "Stockholm": (59.329, 18.069), "Göteborg": (57.709, 11.974), "Malmö": (55.605, 13.0)}

    def km(a, b):  # storcirkelavstånd, räcker för proportionerna
        (la1, lo1), (la2, lo2) = [(math.radians(x), math.radians(y)) for x, y in (a, b)]
        return 6371 * math.acos(min(1, math.sin(la1) * math.sin(la2) + math.cos(la1) * math.cos(la2) * math.cos(lo2 - lo1)))
    page = oppna(webblasare, bas + "gruvkartan/index.html")
    pos = {t: (x, y) for t, x, y, *_ in page.evaluate("DATA.stader")}
    page.context.close()
    par = [("Malmö", "Göteborg"), ("Göteborg", "Stockholm"), ("Kiruna", "Luleå"), ("Östersund", "Luleå"), ("Malmö", "Kiruna"), ("Stockholm", "Östersund")]
    kvot = {f"{a}–{b}": math.dist(pos[a], pos[b]) / km(STAD[a], STAD[b]) for a, b in par}
    snitt = sum(kvot.values()) / len(kvot)
    fel = {k: f"{(v / snitt - 1) * 100:+.1f} %" for k, v in kvot.items() if abs(v / snitt - 1) > 0.02}
    assert not fel, f"kartan är förvrängd, avstånd jämfört med verkligheten: {fel}"
