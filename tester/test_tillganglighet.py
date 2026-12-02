"""Tillgänglighet med axe-core (samma regler som många granskningsverktyg använder, WCAG 2.1 AA).

Testet fallerar på allvarliga och kritiska brister (t.ex. för låg kontrast, knappar utan namn,
formulärfält utan etikett). Mindre anmärkningar skrivs ut men stoppar inte.
Körs i alla fyra temalägen, eftersom kontrasten skiljer sig: Auto med ljust och med mörkt system,
och temaknappens Papper/Natt när de går emot systemets inställning (Samira bad om kontrollen 2 dec 2026).
Gruvkartans undervyer (projekt, Arnes lista, processen, om datan) granskas också, med korten utfällda.
"""
import pytest
from axe_playwright_python.sync_playwright import Axe

from test_sajt import SIDOR, VYER  # noqa: F401  (fixturer hämtas via conftest)

AXE = Axe()
REGLER = {"runOnly": {"type": "tag", "values": ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]}}


# (systemets inställning, sparat val i temaknappen)
TEMAN = {"auto-ljust": ("light", None), "auto-morkt": ("dark", None), "papper-i-morkt-system": ("dark", "light"), "natt-i-ljust-system": ("light", "dark")}
GRUVVYER = [f"gruvkartan/#{v}" for v in ("projekt", "arne", "processen", "om")]


@pytest.mark.parametrize("tema", TEMAN)
@pytest.mark.parametrize("sida", SIDOR + GRUVVYER)
def test_tillganglighet(bas, webblasare, sida, tema):
    system, val = TEMAN[tema]
    ctx = webblasare.new_context(viewport=VYER["dator"], color_scheme=system)
    if val:
        ctx.add_init_script(f"try {{ localStorage.setItem('tema', '{val}') }} catch (e) {{}}")
    page = ctx.new_page()
    page.goto(bas + sida, wait_until="networkidle")
    assert page.evaluate("getComputedStyle(document.documentElement).colorScheme") == (val or system), "temat slog inte igenom"
    page.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)")
    res = AXE.run(page, options=REGLER).response
    allvarliga = [v for v in res["violations"] if v["impact"] in ("serious", "critical")]
    for v in res["violations"]:
        print(f"[{v['impact']}] {v['id']}: {v['help']} ({len(v['nodes'])} st)")
    ctx.close()
    assert not allvarliga, "\n".join(f"{v['id']}: {v['help']} – t.ex. {v['nodes'][0]['target']}" for v in allvarliga)
