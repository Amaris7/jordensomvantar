"""Tar fram datan till diagrammet "AMOC vid 26,5° N" på AMOC-sidan.

    python amoc/rapid.py          (kräver netCDF4: pip install netCDF4)

Källa (i amoc/data/): moc_transports.nc – RAPID-MOCHA, AMOC-transport vid 26,5° N (variabeln moc_mar_hc10,
Sv), version v2024.1a, april 2004 – mars 2024, mätvärden var 12:e timme. https://rapid.ac.uk
Samma data som graf D i avsnitt 2.

Räknar: månadsmedel, 12 månaders glidande medel och en linjär trend (minsta kvadrat) på månadsmedlen.
Trenden jämförs med McCarthy et al. 2025 (GRL): −1,0 Sv per decennium, spann 0,4–1,6, för 2004–2023.
Skriver amoc/rapid.json.
"""
import datetime, json, os

import netCDF4 as nc
import numpy as np

H = os.path.dirname(os.path.abspath(__file__))


def main():
    m = nc.Dataset(f"{H}/data/moc_transports.nc")
    t = m["time"]; v = m["moc_mar_hc10"]
    assert v.units.strip() == "Sv", v.units
    datum = nc.num2date(t[:], t.units, getattr(t, "calendar", "standard"))
    x = np.ma.filled(v[:].astype(float), np.nan)
    ok = np.isfinite(x) & (np.abs(x) < 100)
    man = {}
    for d, xi, o in zip(datum, x, ok):
        if o: man.setdefault((d.year, d.month), []).append(xi)
    nycklar = sorted(man)
    # inga hål i serien
    for (y0, m0), (y1, m1) in zip(nycklar, nycklar[1:]):
        assert (y1 * 12 + m1) - (y0 * 12 + m0) == 1, f"månad saknas efter {y0}-{m0}"
    manad = [[y, mo, round(float(np.mean(man[(y, mo)])), 3)] for y, mo in nycklar]
    ar = np.array([y + (mo - 0.5) / 12 for y, mo, _ in manad]); val = np.array([r[2] for r in manad])
    glid = np.convolve(val, np.ones(12) / 12, mode="valid")  # centrerat mellan månad i och i+11
    glid_x = (ar[:len(glid)] + ar[11:11 + len(glid)]) / 2
    k, b = np.polyfit(ar, val, 1)
    ut = {"skapad": datetime.date.today().isoformat(), "version": getattr(m, "version", ""),
          "forsta": f"{nycklar[0][0]}-{nycklar[0][1]:02d}", "sista": f"{nycklar[-1][0]}-{nycklar[-1][1]:02d}",
          "manad": manad, "glidande12": [[round(float(a), 4), round(float(g), 3)] for a, g in zip(glid_x, glid)],
          "medel": round(float(val.mean()), 2), "trend_sv_per_decennium": round(float(k * 10), 2),
          "trend_linje": [[float(ar[0]), round(float(k * ar[0] + b), 3)], [float(ar[-1]), round(float(k * ar[-1] + b), 3)]],
          "mccarthy": {"trend": -1.0, "spann": [0.4, 1.6], "period": "2004–2023", "id": "mccarthy-2025"},
          "kalla": "RAPID-MOCHA 26,5° N", "kalla_url": "https://rapid.ac.uk"}
    json.dump(ut, open(f"{H}/rapid.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"{ut['forsta']}–{ut['sista']}: {len(manad)} månader, medel {ut['medel']} Sv, trend {ut['trend_sv_per_decennium']} Sv/decennium")


if __name__ == "__main__":
    main()
