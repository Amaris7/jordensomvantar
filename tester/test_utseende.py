"""Bildjämförelse: tar skärmbilder av varje sida och jämför med godkända referensbilder i tester/referensbilder/.

Första gången (eller när du medvetet ändrat utseendet) skapar du nya referensbilder:
    UPPDATERA_REFERENS=1 python -m pytest tester/test_utseende.py
Testet fallerar om mer än 0,5 % av bildpunkterna har ändrats tydligt. Skillnaden sparas i tester/skillnader/.
Datum som ändras automatiskt (t.ex. 'Senast genomgången') döljs innan bilden tas.
"""
import os

import pytest
from PIL import Image, ImageChops

from test_sajt import SIDOR

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF, DIFF = os.path.join(W, "tester", "referensbilder"), os.path.join(W, "tester", "skillnader")
VYER = {"dator": (1366, 900), "mobil": (390, 844)}
DOLJ = "#meta, .tmeta, .hero .meta, #om-text, #om, .events .d, #ms"


# Typsnitt renderas olika på Mac och Linux, så jämförelsen körs bara lokalt, inte i GitHub Actions.
@pytest.mark.skipif(bool(os.environ.get("CI")), reason="bildjämförelse körs bara lokalt")
@pytest.mark.parametrize("vy", VYER)
@pytest.mark.parametrize("sida", SIDOR)
def test_utseende(bas, webblasare, sida, vy):
    w, h = VYER[vy]
    ctx = webblasare.new_context(viewport={"width": w, "height": h}, color_scheme="dark", reduced_motion="reduce")
    page = ctx.new_page(); page.goto(bas + sida, wait_until="networkidle")
    page.add_style_tag(content=f"{DOLJ} {{ visibility: hidden !important }}")
    namn = sida.replace("/", "_").replace(".html", "") + f"_{vy}.png"
    os.makedirs(REF, exist_ok=True); os.makedirs(DIFF, exist_ok=True)
    ny = os.path.join(DIFF, "ny_" + namn)
    page.screenshot(path=ny, full_page=False)
    ctx.close()
    ref = os.path.join(REF, namn)
    if os.environ.get("UPPDATERA_REFERENS") or not os.path.exists(ref):
        os.replace(ny, ref); pytest.skip(f"ny referensbild sparad: {namn}")
    a, b = Image.open(ref).convert("RGB"), Image.open(ny).convert("RGB")
    if a.size != b.size:
        pytest.fail(f"{namn}: storleken ändrades {a.size} → {b.size}")
    d = ImageChops.difference(a, b).convert("L").point(lambda v: 255 if v > 40 else 0)
    andel = sum(d.histogram()[255:]) / (a.size[0] * a.size[1])
    if andel > 0.005:
        d.save(os.path.join(DIFF, "skillnad_" + namn))
        pytest.fail(f"{namn}: {andel:.1%} av bildpunkterna har ändrats – se tester/skillnader/. Om ändringen är avsiktlig: kör med UPPDATERA_REFERENS=1")
    os.remove(ny)
