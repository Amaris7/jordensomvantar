"""Gruvkartan: bygger site/data.json från SGU:s öppna register + den kurerade filen projekt.json.

    python bygg.py            # hämtar färskt från SGU:s API och bygger
    python bygg.py --offline  # bygger från redan hämtade filer i data/

Koncessioner som inte fanns vid förra körningen märks som nya (data/forra_koncessioner.json).
Skriver ../gruvkartan/data.json och bygger sedan om hela sajten (../bygg.py).
"""
import json, math, os, re, sys, datetime, subprocess, urllib.request
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
D, WEB = f"{HERE}/data", os.path.dirname(HERE)
SITE = f"{WEB}/gruvkartan"
API = "https://api.sgu.se/oppnadata/mineralrattigheter/ogc/features/v1/collections/{}/items?f=application%2Fgeo%2Bjson&limit=1000"
COLL = ["bearbetningskoncessioner-beviljade", "bearbetningskoncessioner-ansokta"]

MINERAL_GRUPP = {
    "järn som förekommer i berggrunden": "Järn", "koppar": "Koppar", "zink": "Zink och bly", "bly": "Zink och bly",
    "guld": "Guld och silver", "silver": "Guld och silver",
    "nickel": "Nickel, kobolt m.m.", "kobolt": "Nickel, kobolt m.m.", "palladium": "Nickel, kobolt m.m.", "platina": "Nickel, kobolt m.m.", "krom": "Nickel, kobolt m.m.",
    "grafit": "Grafit", "lantan och lantanider": "Sällsynta jordartsmetaller", "skandium": "Sällsynta jordartsmetaller", "yttrium": "Sällsynta jordartsmetaller",
    "vanadin": "Vanadin", "litium": "Litium m.m.", "tantal": "Litium m.m.", "niob": "Litium m.m.", "tenn": "Litium m.m.",
    "uran": "Uran", "apatit": "Fosfor (apatit)",
}


def hamta():
    for c in COLL:
        with urllib.request.urlopen(API.format(c), timeout=60) as r:
            open(f"{D}/{c}.geojson", "wb").write(r.read())


def bas(namn):
    return re.sub(r"\s*K nr \d+$", "", namn).strip()


def centroid(geom):
    pts = []
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    for poly in polys:
        pts += poly[0]
    return sum(p[1] for p in pts) / len(pts), sum(p[0] for p in pts) / len(pts)


# --- karta: länsgränser i SWEREF 99 TM (transversal Mercator, mittmeridian 15° Ö, GRS80) ---
# Samma projektion som Lantmäteriets Sverigekartor, så att landets form blir rätt i både norr och söder.
# Formlerna är Gauss–Krügers, som Lantmäteriet redovisar dem ("Gauss konforma projektion").
_A, _F = 6378137.0, 1 / 298.257222101
_E2, _N = _F * (2 - _F), _F / (2 - _F)
_AR = _A / (1 + _N) * (1 + _N ** 2 / 4 + _N ** 4 / 64)
_PA, _PB = _E2, (5 * _E2 ** 2 - _E2 ** 3) / 6
_PC, _PD = (104 * _E2 ** 3 - 45 * _E2 ** 4) / 120, 1237 * _E2 ** 4 / 1260
_BETA = [_N / 2 - 2 * _N ** 2 / 3 + 5 * _N ** 3 / 16 + 41 * _N ** 4 / 180,
         13 * _N ** 2 / 48 - 3 * _N ** 3 / 5 + 557 * _N ** 4 / 1440,
         61 * _N ** 3 / 240 - 103 * _N ** 4 / 140,
         49561 * _N ** 4 / 161280]


def sweref(lat, lon):
    """Grader (WGS84) -> SWEREF 99 TM (norr, öst) i meter."""
    f, dl = math.radians(lat), math.radians(lon - 15)
    sf = math.sin(f)
    fs = f - sf * math.cos(f) * (_PA + _PB * sf ** 2 + _PC * sf ** 4 + _PD * sf ** 6)
    xi, eta = math.atan(math.tan(fs) / math.cos(dl)), math.atanh(math.cos(fs) * math.sin(dl))
    n = xi + sum(b * math.sin(2 * j * xi) * math.cosh(2 * j * eta) for j, b in enumerate(_BETA, 1))
    e = eta + sum(b * math.cos(2 * j * xi) * math.sinh(2 * j * eta) for j, b in enumerate(_BETA, 1))
    return 0.9996 * _AR * n, 0.9996 * _AR * e + 500000


# kartrutan: Sverige ryms i 846 enheters höjd, med 4 enheters marginal
_KANT = {"n0": 7680000, "n1": 6125000, "e0": 260000, "e1": 925000}
_SKALA = 838 / (_KANT["n0"] - _KANT["n1"])


def xy(lat, lon):
    n, e = sweref(lat, lon)
    return round((e - _KANT["e0"]) * _SKALA + 4, 1), round((_KANT["n0"] - n) * _SKALA + 4, 1)


KARTBOX = f"0 0 {round((_KANT['e1'] - _KANT['e0']) * _SKALA + 8)} 846"
# sista fältet: etiketten till vänster om punkten (Kirunas gruvor ligger öster om staden och skymmer annars namnet)
STADER = [["Kiruna", 67.856, 20.225, "v"], ["Luleå", 65.584, 22.155], ["Umeå", 63.826, 20.263], ["Östersund", 63.179, 14.636],
          ["Stockholm", 59.329, 18.069], ["Göteborg", 57.709, 11.974], ["Malmö", 55.605, 13.0]]


def lan_paths():
    out = []
    for f in json.load(open(f"{D}/lan.geojson"))["features"]:
        g = f["geometry"]; polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        d = ""
        for poly in polys:
            ring, last = [], None
            for lon, lat in poly[0]:
                p = xy(lat, lon)
                if p != last: ring.append(p); last = p
            if len(ring) > 3:
                d += "M" + "L".join(f"{x},{y}" for x, y in ring) + "Z"
        out.append({"namn": f["properties"]["name"], "d": d})
    return out


def main():
    if "--offline" not in sys.argv:
        hamta()
    kur = json.load(open(f"{HERE}/projekt.json"))
    grupp = kur["bolagsgrupp"]
    feats = json.load(open(f"{D}/{COLL[0]}.geojson"))["features"]
    feats += [f for f in json.load(open(f"{D}/{COLL[1]}.geojson"))["features"] if f["properties"]["status"] == "Ansökt"]
    export = max(f["properties"]["export_date"][:10] for f in feats)

    forra_fil = f"{D}/forra_koncessioner.json"
    forra = set(json.load(open(forra_fil))) if os.path.exists(forra_fil) else None
    nu = sorted({f["properties"]["permitid"] for f in feats})

    per_bas = defaultdict(list)
    for f in feats:
        p = f["properties"]; lat, lon = centroid(f["geometry"])
        per_bas[bas(p["name"])].append({
            "namn": p["name"], "status": p["status"], "id": p["permitid"], "diarienr": p.get("diarynr") or "",
            "ansokt": (p.get("appl_date") or "")[:10], "beslut": (p.get("dec_date") or "")[:10], "giltig_till": (p.get("validto") or "")[:10],
            "ha": round(p["area_ha"] or 0, 1), "mineral": [m.strip() for m in (p["mineral"] or "").split(",") if m.strip()],
            "lan": p["county"], "kommun": p["municipal"], "agare": p["owners"], "lat": lat, "lon": lon,
            "ny": forra is not None and p["permitid"] not in forra,
        })

    anvanda, platser = set(), []

    def bygg_plats(base, kon):
        mineral = sorted({m for k in kon for m in k["mineral"]})
        agare = sorted({re.sub(r"\s*\(\d+%\)", "", a.strip()) for k in kon for a in k["agare"].split(";")})
        kommuner = sorted({x.strip() for k in kon for x in k["kommun"].split(",")})
        lat = sum(k["lat"] for k in kon) / len(kon); lon = sum(k["lon"] for k in kon) / len(kon)
        st = {k["status"] for k in kon}
        return {
            "lan": kon[0]["lan"], "kommun": ", ".join(kommuner), "agare": agare,
            "bolag": grupp.get(agare[0], agare[0]) if agare else "",
            "mineral": mineral, "grupper": sorted({MINERAL_GRUPP.get(m, "Övrigt") for m in mineral}),
            "ha": round(sum(k["ha"] for k in kon), 1), "lat": lat, "lon": lon,
            "koncessioner": sorted([{x: k[x] for x in ("namn", "status", "diarienr", "ansokt", "beslut", "giltig_till", "ha", "ny")} for k in kon], key=lambda k: k["namn"]),
            "auto_fas": "ansokt" if st == {"Ansökt"} else "overkl" if any("Överklagad" in s for s in st) else "ejbedomd",
        }

    alla = {k["namn"]: k for ks in per_bas.values() for k in ks}
    tagna = set()
    for pr in kur["projekt"]:
        kon = [k for b in pr["sgu"] for k in (per_bas.get(b) or ([alla[b]] if b in alla else []))]
        tagna.update(k["namn"] for k in kon)
        miss = [b for b in pr["sgu"] if b not in per_bas and b not in alla]
        if miss:
            print("VARNING: finns inte i registret:", pr["id"], miss)
        s = bygg_plats(pr["sgu"][0], kon) if kon else {
            "lan": pr.get("lan", ""), "kommun": pr.get("kommun", ""), "agare": [], "bolag": pr.get("bolag", ""), "mineral": [],
            "grupper": pr.get("huvud", []), "ha": 0, "lat": pr["plats"][0], "lon": pr["plats"][1], "koncessioner": []}
        s.pop("auto_fas", None)
        s.update({k: v for k, v in pr.items() if k not in ("sgu", "plats")})
        s["grupper"] = sorted(set(s["grupper"]) | set(pr.get("huvud", [])))
        platser.append(s)

    for base, kon in sorted(per_bas.items()):
        kon = [k for k in kon if k["namn"] not in tagna]
        if not kon:
            continue
        s = bygg_plats(base, kon)
        s.update({"id": re.sub(r"[^a-z0-9]+", "-", base.lower().translate(str.maketrans("åäöé", "aaoe"))).strip("-"),
                  "namn": base, "fas": s.pop("auto_fas")})
        platser.append(s)

    for s in platser:
        s["x"], s["y"] = xy(s["lat"], s["lon"])
        s["lat"], s["lon"] = round(s["lat"], 4), round(s["lon"], 4)
        s["ny"] = any(k["ny"] for k in s["koncessioner"])

    os.makedirs(SITE, exist_ok=True)
    out = {"uppdaterad": datetime.date.today().isoformat(), "sgu_export": export,
           "antal_koncessioner": sum(len(s["koncessioner"]) for s in platser), "platser": platser, "lan": lan_paths(),
           "kartbox": KARTBOX, "stader": [[t, *xy(la, lo), *v] for t, la, lo, *v in STADER]}
    json.dump(out, open(f"{SITE}/data.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    json.dump(nu, open(forra_fil, "w"))
    nya = [k["namn"] for s in platser for k in s["koncessioner"] if k["ny"]]
    print(f"{len(platser)} platser, {out['antal_koncessioner']} koncessioner/ansökningar, SGU-export {export}",
          f"| nya sedan förra körningen: {', '.join(nya) if nya else 'inga' if forra is not None else '(första körningen)'}")
    subprocess.run([sys.executable, os.path.join(WEB, "bygg.py")], check=True)


if __name__ == "__main__":
    main()
