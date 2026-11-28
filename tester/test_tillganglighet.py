"""Tillgänglighet med axe-core (samma regler som många granskningsverktyg använder, WCAG 2.1 AA).

Testet fallerar på allvarliga och kritiska brister (t.ex. för låg kontrast, knappar utan namn,
formulärfält utan etikett). Mindre anmärkningar skrivs ut men stoppar inte.
Körs i både ljust och mörkt tema, eftersom kontrasten skiljer sig.
"""
import pytest
from axe_playwright_python.sync_playwright import Axe

from test_sajt import SIDOR, VYER  # noqa: F401  (fixturer hämtas via conftest)

AXE = Axe()
REGLER = {"runOnly": {"type": "tag", "values": ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]}}


@pytest.mark.parametrize("tema", ["light", "dark"])
@pytest.mark.parametrize("sida", SIDOR)
def test_tillganglighet(bas, webblasare, sida, tema):
    ctx = webblasare.new_context(viewport=VYER["dator"], color_scheme=tema)
    page = ctx.new_page()
    page.goto(bas + sida, wait_until="networkidle")
    res = AXE.run(page, options=REGLER).response
    allvarliga = [v for v in res["violations"] if v["impact"] in ("serious", "critical")]
    for v in res["violations"]:
        print(f"[{v['impact']}] {v['id']}: {v['help']} ({len(v['nodes'])} st)")
    ctx.close()
    assert not allvarliga, "\n".join(f"{v['id']}: {v['help']} – t.ex. {v['nodes'][0]['target']}" for v in allvarliga)
