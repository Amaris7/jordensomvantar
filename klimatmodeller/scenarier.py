"""Tar fram datan till diagrammet "Vart CMIP7-scenarierna tar temperaturen" på sidan Klimatmodellerna.

    python klimatmodeller/scenarier.py

Källor (i klimatmodeller/data/):
  cmip7_gsat_markers.csv – ScenarioMIP-CMIP7-databasen, IIASA: global yttemperatur (GSAT) för de sju
      markörscenarierna, beräknad med emulatorn MAGICC v7.6.0a3. Median samt 33:e och 67:e percentilen,
      jämfört med 1850–1900. https://scenariomip.apps.ece.iiasa.ac.at
  hadcrut_5.2.0.0.csv – Met Office Hadley Centre/CRU, HadCRUT 5.2, årsmedel relativt 1961–1990.
      Räknas om till 1850–1900 genom att dra av medelvärdet för 1850–1900. Innevarande år tas inte med
      (ofullständigt). https://www.metoffice.gov.uk/hadobs/hadcrut5/
Samma data som graf 12 i avsnitt 1 (värdena för 2100 stämmer: 3,4 / 2,8 / 2,7 / 2,2 / 1,6 / 1,5 / 1,4 °C).
Skriver klimatmodeller/scenarier.json.
"""
import csv, datetime, json, os

H = os.path.dirname(os.path.abspath(__file__))
NAMN = {  # kod, svenskt namn, färg (loggans skala: kallt blått → varmt rött)
    "Very Low - SSP1 (Marker)": ("VL", "Mycket låg", "#5AA8FF"),
    "Low-to-Negative - SSP2 (Marker)": ("LN", "Låg till negativ", "#7DBBFF"),
    "Low - SSP2 (Marker)": ("L", "Låg", "#A9D4FF"),
    "Medium-to-Low - SSP2 (Marker)": ("ML", "Medel–låg", "#F2EEE6"),
    "High-to-Low - SSP5 (Marker)": ("HL", "Hög till låg", "#FFC266"),
    "Medium - SSP2 (Marker)": ("M", "Medel", "#FF7A3D"),
    "High - SSP3 (Marker)": ("H", "Hög", "#FF3D57"),
}


def main():
    rader = list(csv.DictReader(open(f"{H}/data/cmip7_gsat_markers.csv", encoding="utf-8")))
    ser = {}
    for r in rader:
        k = r["scenario"]; v = r["variable"]
        p = "median" if "Median" in v else "p33" if "33rd" in v else "p67" if "67th" in v else None
        assert p and r["unit"] == "°C", (v, r["unit"])
        ser.setdefault(k, {}).setdefault(p, {})[int(r["year"])] = float(r["value"])
    assert set(ser) == set(NAMN), set(ser) ^ set(NAMN)
    scen = []
    for k, (kod, namn, farg) in NAMN.items():
        d = ser[k]; ar = sorted(d["median"])
        assert ar[0] <= 2020 and ar[-1] == 2100 and ar == list(range(ar[0], 2101)), f"{kod}: år saknas"
        for y in ar:  # percentilerna ska omsluta medianen
            assert d["p33"][y] <= d["median"][y] + 1e-9 <= d["p67"][y] + 2e-9, (kod, y)
        scen.append({"kod": kod, "namn": namn, "farg": farg, "modell": r_modell(rader, k),
                     "ar": ar, "median": [round(d["median"][y], 3) for y in ar],
                     "p33": [round(d["p33"][y], 3) for y in ar], "p67": [round(d["p67"][y], 3) for y in ar],
                     "ar2100": round(d["median"][2100], 2), "p33_2100": round(d["p33"][2100], 2), "p67_2100": round(d["p67"][2100], 2)})
    hc = list(csv.DictReader(open(f"{H}/data/hadcrut_5.2.0.0.csv", encoding="utf-8")))
    bas = [float(x["Anomaly (deg C)"]) for x in hc if 1850 <= int(x["Time"]) <= 1900]
    assert len(bas) == 51
    b = sum(bas) / len(bas)
    sista = datetime.date.today().year - 1
    obs = [[int(x["Time"]), round(float(x["Anomaly (deg C)"]) - b, 3)] for x in hc if int(x["Time"]) <= sista]
    ut = {"skapad": datetime.date.today().isoformat(), "bas_1961_1990_till_1850_1900": round(-b, 3),
          "observerat": obs, "scenarier": sorted(scen, key=lambda s: -s["ar2100"]),
          "kallor": {"scenarier": "ScenarioMIP-CMIP7-databasen, IIASA (MAGICC v7.6.0a3, markörscenarierna)",
                     "scenarier_url": "https://scenariomip.apps.ece.iiasa.ac.at",
                     "observerat": "HadCRUT 5.2 (Met Office Hadley Centre/CRU)",
                     "observerat_url": "https://www.metoffice.gov.uk/hadobs/hadcrut5/"}}
    json.dump(ut, open(f"{H}/scenarier.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    for s in ut["scenarier"]:
        print(f"{s['namn']:18s} 2100: {s['ar2100']:.2f} °C (33–67 %: {s['p33_2100']:.2f}–{s['p67_2100']:.2f})")
    print(f"Observerat {obs[0][0]}–{obs[-1][0]}, senaste {obs[-1][1]:.2f} °C")


def r_modell(rader, k):
    return next(r["model"] for r in rader if r["scenario"] == k)


if __name__ == "__main__":
    main()
