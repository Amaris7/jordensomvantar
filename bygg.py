"""Jorden som väntar – bygger hela sajten (statiska filer för GitHub Pages).

    python bygg.py

Sätter ihop sidorna av mallarna i mallar/ och datan:
  index.html              ← mallar/start.html (startsidan, bara hero och länkar)
  avsnitt/index.html      ← mallar/avsnitt.html + innehall/avsnitt.json
  gruvkartan/index.html   ← gruvplaner/mall.html + gruvkartan/data.json  (data.json skrivs av gruvplaner/bygg.py)
  amoc/index.html         ← mallar/amoc.html + amoc/studier.json
  klimatmodeller/index.html ← mallar/klimatmodeller.html + klimatmodeller/cmip7.json + tipmip_ipcc.json + oversikt.json
Sidhuvud, sidfot och <head> kommer från mallar/head.html, sidhuvud.html och sidfot.html.
Hela mappen (utom mallar/, innehall/ och bygg.py, som inte skadar) kan läggas upp som den är.
"""
import json, os, datetime

W = os.path.dirname(os.path.abspath(__file__))
GRUV_MALL = os.path.join(W, "gruvplaner", "mall.html")


def las(p):
    return open(p, encoding="utf-8").read()


PODD_NAMN = {"alla": "Alla plattformar", "spotify": "Spotify", "apple": "Apple Podcasts", "podbean": "Podbean", "youtube": "YouTube", "rss": "RSS-flöde"}
PODD = {}  # fylls i main() från innehall/avsnitt.json


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def poddlankar(klass):
    """Poddens plattformar som klickbara länkar. Tomma hoppas över; finns ingen alls blir det inget."""
    l = [(k, u) for k, u in PODD.items() if u and k in PODD_NAMN]
    if not l:
        return ""
    return f'<ul class="{klass}">' + "".join(f'<li><a href="{esc(u)}" rel="noopener"{' class="alla"' if k == "alla" else ""}>{PODD_NAMN[k]}</a></li>' for k, u in l) + "</ul>"


def sida(mall, root, aktiv, data, ut):
    lista = poddlankar("podd")
    mall = mall.replace("/*PODD_JSON*/{}", json.dumps(PODD, ensure_ascii=False))
    mall = mall.replace("<!--PODD-->", f'<div class="lyssna"><h2>Lyssna på podden</h2>{lista}</div>' if lista else "")
    head = las(f"{W}/mallar/head.html").replace("{ROOT}", root)
    hdr = las(f"{W}/mallar/sidhuvud.html").replace("{ROOT}", root).replace(f'data-nav="{aktiv}"', f'data-nav="{aktiv}" aria-current="page"')
    fot = las(f"{W}/mallar/sidfot.html").replace("{ROOT}", root)
    fot = fot.replace("<!--PODD-->", f"<div><h4>Lyssna</h4>{lista}</div>" if lista else "")
    for k, v in (("<!--HEAD-->", head), ("<!--SIDHUVUD-->", hdr), ("<!--SIDFOT-->", fot)):
        assert k in mall, f"{ut}: saknar {k}"
        mall = mall.replace(k, v, 1)
    if data is not None:
        assert "/*DATA*/null" in mall
        mall = mall.replace("/*DATA*/null", json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
    os.makedirs(os.path.dirname(f"{W}/{ut}"), exist_ok=True)
    open(f"{W}/{ut}", "w", encoding="utf-8").write(mall)
    print(f"  {ut}  ({len(mall) // 1024} kB)")


def _scenarier(km):
    """Datan till diagrammet på Klimatmodellerna (skapas av klimatmodeller/scenarier.py)."""
    sc = json.load(open(f"{km}/scenarier.json", encoding="utf-8"))
    return {"scenarier": sc["scenarier"], "observerat": sc["observerat"], "kallor": sc["kallor"],
            "observerat_sista": sc["observerat"][-1][0], "observerat_senaste": sc["observerat"][-1][1]}


def main():
    gruv = json.load(open(f"{W}/gruvkartan/data.json", encoding="utf-8"))
    amoc = json.load(open(f"{W}/amoc/studier.json", encoding="utf-8"))
    inn = json.load(open(f"{W}/innehall/avsnitt.json", encoding="utf-8"))
    avsnitt = inn["avsnitt"]
    PODD.update(inn.get("podd", {}))

    print("Bygger sajten:")
    sida(las(f"{W}/mallar/start.html"), "", "start", None, "index.html")
    sida(las(f"{W}/mallar/avsnitt.html"), "../", "avsnitt", avsnitt, "avsnitt/index.html")
    sida(las(GRUV_MALL), "../", "gruvkartan", gruv, "gruvkartan/index.html")
    km = f"{W}/klimatmodeller"
    if os.path.exists(f"{km}/cmip7.json") and os.path.exists(f"{km}/tipmip_ipcc.json"):
        c7 = json.load(open(f"{km}/cmip7.json", encoding="utf-8")); tp = json.load(open(f"{km}/tipmip_ipcc.json", encoding="utf-8"))
        sida(las(f"{W}/mallar/klimatmodeller.html"), "../", "klimatmodeller",
             {"genomgang_datum": max(c7["genomgang_datum"], tp["genomgang_datum"]), "idag": datetime.date.today().isoformat(), "cmip7": c7, "tip": tp, **_scenarier(km),
              "oversikt": json.load(open(f"{km}/oversikt.json", encoding="utf-8")) if os.path.exists(f"{km}/oversikt.json") else None,
              "avsnitt": next((a for a in avsnitt if "klimatmodeller" in a["amnen"]), None)}, "klimatmodeller/index.html")
    else:
        print("  (klimatmodeller: data saknas än, hoppar över)")
    sida(las(f"{W}/mallar/amoc.html"), "../", "amoc", {**amoc, "rapid": json.load(open(f"{W}/amoc/rapid.json", encoding="utf-8")), "avsnitt": next((a for a in avsnitt if "amoc" in a["amnen"]), None)}, "amoc/index.html")


if __name__ == "__main__":
    main()
