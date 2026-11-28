"""Letar efter nya studier till bevakningarna och skriver en förslagslista för granskning.

    python kontroller/nya_studier.py               # senaste 45 dagarna
    python kontroller/nya_studier.py --dagar 120

Söker i OpenAlex (öppet register över forskningspublikationer, gratis och utan nyckel) efter
referentgranskade artiklar om ämnena nedan som inte redan finns på sajten.
Resultatet skrivs till kontroller/forslag.md och kontroller/forslag.json.

Inget läggs till på sajten automatiskt. Varje förslag ska läsas och verifieras mot originalet
innan det förs in i amoc/studier.json eller klimatmodeller/*.json.
"""
import datetime, json, os, re, sys, urllib.parse, urllib.request

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOK = {
    "amoc": ["Atlantic Meridional Overturning", "AMOC collapse", "AMOC weakening", "AMOC tipping"],
    "klimatmodeller": ["CMIP7", "TIPMIP", "ScenarioMIP CMIP7", "tipping point modelling intercomparison"],
}
FILER = {"amoc": ["amoc/studier.json"], "klimatmodeller": ["klimatmodeller/cmip7.json", "klimatmodeller/tipmip_ipcc.json"]}
TYPER = "article|review"  # inga preprints, konferensabstrakt eller dataset


def kanda_doi(amne):
    d = set()
    for p in FILER[amne]:
        p = os.path.join(W, p)
        if os.path.exists(p):
            for s in json.load(open(p, encoding="utf-8")).get("studier", []):
                if s.get("doi"): d.add(re.sub(r"^https?://(dx\.)?doi\.org/", "", s["doi"]).lower())
    return d


def sok(fras, fran):
    q = urllib.parse.urlencode({
        "filter": f'title_and_abstract.search:"{fras}",from_publication_date:{fran},type:{TYPER},has_doi:true',
        "sort": "publication_date:desc", "per-page": "50",
        "select": "doi,title,publication_date,primary_location,authorships,type,cited_by_count",
    })
    req = urllib.request.Request(f"https://api.openalex.org/works?{q}", headers={"User-Agent": "JordenSomVantar-bevakning/1.0"})
    return json.load(urllib.request.urlopen(req, timeout=60)).get("results", [])


def forfattare(w):
    n = [a["author"]["display_name"].split()[-1] for a in w.get("authorships", []) if a.get("author")]
    return "" if not n else n[0] if len(n) == 1 else f"{n[0]} & {n[1]}" if len(n) == 2 else f"{n[0]} et al."


def main():
    dagar = int(sys.argv[sys.argv.index("--dagar") + 1]) if "--dagar" in sys.argv else 45
    fran = (datetime.date.today() - datetime.timedelta(days=dagar)).isoformat()
    ut = {}
    for amne, fraser in SOK.items():
        kanda, sett = kanda_doi(amne), {}
        for f in fraser:
            try:
                for w in sok(f, fran):
                    doi = (w.get("doi") or "").replace("https://doi.org/", "").lower()
                    if not doi or doi in kanda or doi in sett: continue
                    src = ((w.get("primary_location") or {}).get("source") or {})
                    if not src.get("display_name") or "zenodo" in src.get("display_name", "").lower(): continue
                    sett[doi] = {"doi": doi, "titel": w.get("title"), "datum": w.get("publication_date"), "tidskrift": src.get("display_name") or "",
                                 "forfattare": forfattare(w), "typ": w.get("type"), "sokord": f}
            except Exception as e:
                print(f"VARNING: sökningen '{f}' misslyckades: {e}")
        ut[amne] = sorted(sett.values(), key=lambda x: x["datum"] or "", reverse=True)
    json.dump({"sokt": datetime.date.today().isoformat(), "fran": fran, "forslag": ut}, open(f"{W}/kontroller/forslag.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    rader = [f"# Förslag på nya studier ({datetime.date.today().isoformat()})", "",
             f"Publicerade sedan {fran}, hittade i OpenAlex, som inte redan finns på sajten.",
             "**Inget av detta är granskat.** Läs varje studie och verifiera mot originalet innan den förs in.", ""]
    for amne, L in ut.items():
        rader += [f"## {amne} ({len(L)} st)", ""]
        rader += [f"- {x['datum']} · **{x['forfattare']}** · {x['tidskrift']} · [{x['titel']}](https://doi.org/{x['doi']})" for x in L] or ["- Inga nya."]
        rader.append("")
    open(f"{W}/kontroller/forslag.md", "w", encoding="utf-8").write("\n".join(rader))
    print("\n".join(rader))


if __name__ == "__main__":
    main()
