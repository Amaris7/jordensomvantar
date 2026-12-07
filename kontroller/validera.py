"""Validerar all data och de byggda sidorna innan något läggs upp.

    python kontroller/validera.py            # snabbt, utan nätverk
    python kontroller/validera.py --online   # kollar också varje DOI mot Crossref (titel och år)

Avslutar med felkod 1 om något FEL hittas, så att en automatisk uppdatering stoppas.
VARNING skrivs ut men stoppar inte. Använder bara Pythons standardbibliotek.
"""
import datetime, difflib, html.parser, json, os, re, sys, time, urllib.parse, urllib.request

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDAG = datetime.date.today().isoformat()
FEL, VARN = [], []
DOI_RE = re.compile(r"^10\.\d{4,9}/\S+$")
DATUM_RE = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$")
FASER = {"drift", "bygg", "klar", "konc", "overkl", "avslag", "ansokt", "tidig", "vilande", "ejbedomd"}
RIKTN = {"oroande", "lugnande", "blandat/metod"}
AMNEN = {"gruvkartan", "amoc", "klimatmodeller"}


def fel(var, msg): FEL.append(f"{var}: {msg}")
def varn(var, msg): VARN.append(f"{var}: {msg}")
def las(p): return json.load(open(os.path.join(W, p), encoding="utf-8"))


def giltigt_datum(s):
    if not s or not DATUM_RE.match(s):
        return False
    parts = [int(x) for x in s.split("-")] + [1, 1]
    try:
        datetime.date(parts[0], parts[1], parts[2]); return True
    except ValueError:
        return False


# Regressionsregler: varje regel nedan kommer från ett fel som faktiskt har hänt tidigare.
# Se kontroller/REGLER.md för bakgrunden till varje regel.
ABSOLUTA = re.compile(r"\b(kommer att kollapsa|kollapsar säkert|helt säkert|bevisar|aldrig|ingen risk|utesluter)\b", re.I)
OSAKERHETSORD = re.compile(r"(±|–|-|cirka|ca|ungefär|omkring|mellan|till|spann|intervall|osäker|minst|högst|upp till|nära|drygt|knappt|över|under)", re.I)
PREPRINT_DOI = ("10.48550/", "10.5194/egusphere", "10.21203/", "10.2139/ssrn", "10.1101/", "10.31223/", "10.22541/", "10.31219/")


def text_regler(var, s, kraver_datum=False):
    if not s:
        return
    # R1: "m.fl." skrevs i stället för "et al." (avsnitt 2, okt 2026)
    if re.search(r"\bm\.\s?fl\.", s):
        fel(var, "skriver 'm.fl.' – ska vara 'et al.' (R1)")
    # R2: för säkra formuleringar ("Ingen nettokyla" när rapporten sa "osannolikt") – kräver manuell koll
    if ABSOLUTA.search(s):
        varn(var, f"absolut formulering '{ABSOLUTA.search(s).group(0)}' – stämmer den exakt med källans sannolikhetsord? (R2)")
    # R3: procentsiffror utan osäkerhet eller spann (−51 % utan ±8, avsnitt 2)
    for mening in re.split(r"(?<=[.;!?])\s+", s):
        if re.search(r"\d+(,\d+)?\s?(%|procent)", mening) and not OSAKERHETSORD.search(mening):
            varn(var, f"procentsiffra utan spann/osäkerhet: '{mening.strip()[:90]}' (R3)")
    # R4: "i dag"/"nu" med en siffra men utan årtal ("världssnitt i dag 0,6 %" gällde 2010, avsnitt 3)
    if kraver_datum and re.search(r"\b(i dag|idag|just nu|för närvarande)\b", s, re.I) and re.search(r"\d", s) and not re.search(r"\b(19|20)\d\d\b", s):
        varn(var, "'i dag'/'just nu' med siffra men utan årtal – vilket år gäller siffran? (R4)")


def forfattarform(var, f, typ):
    # R5: fel författarform (Swingedouw & Houssais i st.f. et al., Li et al. i st.f. Li & Liu)
    if not f or typ in ("rapport",):
        return
    if re.search(r"\s(och|and|m\.fl\.)\s|,", f):
        fel(var, f"författarformen '{f}' – skriv 'A & B' eller 'A et al.', inte 'och'/'and'/komma (R5)")
    elif not re.fullmatch(r"[^&]+( & [^&]+| et al\.)?", f.strip()):
        fel(var, f"författarformen '{f}' ska vara 'Efternamn', 'A & B' eller 'Efternamn et al.' (R5)")


# ---------- avsnitt ----------
def avsnitt():
    inn = las("innehall/avsnitt.json"); A = inn["avsnitt"]
    # U15: avsnitten gick inte att klicka på och poddlänkarna saknades (påpekat av Samira dec 2026), eftersom länkarna var tomma
    podd = inn.get("podd", {})
    for k, u in podd.items():
        if u and not u.startswith("https://"): fel("podd", f"länken {k} är inte https")
    if not any(podd.values()): varn("podd", "inga länkar till podden (Spotify, Apple, Podbean …) – 'Lyssna på podden' visas inte någonstans")
    nr = [a["nr"] for a in A]
    if len(nr) != len(set(nr)): fel("avsnitt", "dubbla avsnittsnummer")
    for a in A:
        v = f"avsnitt {a.get('nr')}"
        for k in ("nr", "titel", "gast", "roll", "manad", "bild", "text", "amnen", "lankar"):
            if k not in a or a[k] in (None, ""): fel(v, f"saknar fältet {k}")
        if not os.path.exists(os.path.join(W, a.get("bild", ""))): fel(v, f"bilden finns inte: {a.get('bild')}")
        for x in a.get("amnen", []):
            if x not in AMNEN: fel(v, f"okänt ämne {x}")
        for k, u in a.get("lankar", {}).items():
            if u and not u.startswith("https://"): fel(v, f"länken {k} är inte https")
        if not a.get("lankar", {}).get("youtube"): varn(v, "saknar YouTube-länk – bilden och rubriken går inte att klicka på")
        if not any(a.get("lankar", {}).get(k) for k in ("podbean", "spotify", "apple")) and not podd.get("alla"):
            varn(v, "saknar ljudlänk – ingen 'Lyssna på avsnittet'-knapp")
        text_regler(v, a.get("text"))
        if a.get("titel", "").startswith("Samtal med"): varn(v, f"titeln '{a['titel']}' är en platshållare – byt till avsnittets riktiga titel")


# ---------- studier (AMOC, klimatmodeller) ----------
def studier(var, S, nya_fran=None):
    ids = [s.get("id") for s in S]
    for d in {i for i in ids if ids.count(i) > 1}: fel(var, f"id förekommer flera gånger: {d}")
    for s in S:
        v = f"{var}/{s.get('id')}"
        for k in ("id", "forfattare", "ar", "fynd"):
            if not s.get(k): fel(v, f"saknar {k}")
        if not isinstance(s.get("ar"), int) or not 1800 <= s["ar"] <= int(IDAG[:4]): fel(v, f"orimligt år {s.get('ar')}")
        if s.get("datum"):
            if not giltigt_datum(s["datum"]): fel(v, f"ogiltigt datum {s['datum']}")
            elif s["datum"] > IDAG: fel(v, f"datum i framtiden {s['datum']}")
            elif s["datum"][:4] != str(s.get("ar")): varn(v, f"år {s.get('ar')} stämmer inte med datum {s['datum']} (kan vara tryck- och onlinedatum)")
        if s.get("doi"):
            d = re.sub(r"^https?://(dx\.)?doi\.org/", "", s["doi"])
            if not DOI_RE.match(d): fel(v, f"DOI ser fel ut: {s['doi']}")
        if not s.get("doi") and not s.get("url"): varn(v, "saknar både DOI och URL")
        if s.get("riktning") and s["riktning"] not in RIKTN: fel(v, f"okänd riktning {s['riktning']}")
        if s.get("verifierad") is not True: fel(v, "inte verifierad – får inte publiceras")
        if not s.get("metod_omfang") or not s.get("osakerhet"): varn(v, "saknar metod eller osäkerhet")
        if nya_fran and s.get("ny") and (s.get("datum") or "") < nya_fran: varn(v, f"märkt ny men publicerad före {nya_fran}")
        for k in ("forfattare", "fynd", "metod_omfang", "osakerhet"): text_regler(v, s.get(k))
        forfattarform(v, s.get("forfattare"), s.get("typ"))
        # R6: preprints ska vara märkta (van Westen 2024 arXiv märktes som 'ej granskad', avsnitt 2)
        doi = (s.get("doi") or "").lower(); url = (s.get("url") or "").lower()
        if (doi.startswith(PREPRINT_DOI) or any(x in url for x in ("arxiv.org", "egusphere", "researchsquare", "ssrn", "biorxiv", "essopenarchive"))) and s.get("typ") != "preprint":
            fel(v, "är ett preprint (ej referentgranskat) men inte märkt typ 'preprint' (R6)")
    return set(ids)


def rapiddiagram():
    """R10: AMOC-diagrammets siffror räknas om från månadsdatan och stäms av mot McCarthy et al. 2025."""
    p = os.path.join(W, "amoc", "rapid.json")
    if not os.path.exists(p): fel("amoc/diagram", "rapid.json saknas – kör amoc/rapid.py"); return
    R = json.load(open(p, encoding="utf-8")); M = R["manad"]
    for (y0, m0, _), (y1, m1, _) in zip(M, M[1:]):
        if (y1 * 12 + m1) - (y0 * 12 + m0) != 1: fel("amoc/diagram", f"månad saknas efter {y0}-{m0:02d} (R10)")
    v = [x[2] for x in M]; n = len(v)
    if abs(sum(v) / n - R["medel"]) > 0.006: fel("amoc/diagram", f"medel {R['medel']} stämmer inte med datan {sum(v) / n:.3f} (R10)")
    xs = [y + (mo - 0.5) / 12 for y, mo, _ in M]; mx = sum(xs) / n; my = sum(v) / n
    k = sum((a - mx) * (b - my) for a, b in zip(xs, v)) / sum((a - mx) ** 2 for a in xs)
    if abs(k * 10 - R["trend_sv_per_decennium"]) > 0.006: fel("amoc/diagram", f"trenden {R['trend_sv_per_decennium']} stämmer inte med omräkningen {k * 10:.3f} (R10)")
    lo, hi = R["mccarthy"]["spann"]
    if not lo <= -R["trend_sv_per_decennium"] <= hi: fel("amoc/diagram", f"trenden {R['trend_sv_per_decennium']} ligger utanför McCarthy et al. 2025:s spann {lo}–{hi} – förklara skillnaden (R10)")
    for i, (x, g) in enumerate(R["glidande12"][:5] + R["glidande12"][-5:]):
        j = R["glidande12"].index([x, g])
        if abs(sum(v[j:j + 12]) / 12 - g) > 0.006: fel("amoc/diagram", f"glidande medel vid {x:.2f} stämmer inte (R10)")
    if not 10 <= R["medel"] <= 25: fel("amoc/diagram", f"orimligt medel {R['medel']} Sv")


def amoc():
    rapiddiagram()
    D = las("amoc/studier.json")
    ids = studier("amoc", D["studier"], nya_fran="2026-09-01")
    for l in D.get("lagesbild", []):
        for k in l.get("kallor", []):
            if k not in ids: fel("amoc/lägesbild", f"'{l['rubrik']}' hänvisar till okänd studie {k}")
        text_regler("amoc/lägesbild", l.get("text"))


def klimatmodeller():
    p1, p2 = "klimatmodeller/cmip7.json", "klimatmodeller/tipmip_ipcc.json"
    if not (os.path.exists(os.path.join(W, p1)) and os.path.exists(os.path.join(W, p2))):
        varn("klimatmodeller", "data saknas – sidan byggs inte"); return
    C, T = las(p1), las(p2)
    studier("klimatmodeller/cmip7", C.get("studier", []), nya_fran="2026-10-01")
    studier("klimatmodeller/tipmip", T.get("studier", []), nya_fran="2026-10-01")
    for m in C.get("milstolpar", []) + T.get("milstolpar", []):
        v = f"klimatmodeller/milstolpe {m.get('datum')}"
        if not giltigt_datum(m.get("datum")): fel(v, "ogiltigt datum")
        elif m["datum"] > IDAG and not m.get("plan"): fel(v, "ligger i framtiden men är inte märkt som plan")
        if not m.get("kalla"): varn(v, "saknar källa")
    scenariodiagram()
    oversikt()
    for u in C.get("anvandare", []):
        v = f"klimatmodeller/användare {u.get('namn')}"
        if u.get("status") not in {"publicerat", "körs", "planerar", "använder ännu CMIP6"}: fel(v, f"okänd status {u.get('status')}")
        if not u.get("kalla"): fel(v, "saknar källa")
        if u.get("verifierad") is not True: fel(v, "inte verifierad")


def oversikt():
    """Översikten 'Hur långt har de kommit?' och 'Vad väntar?': varje steg och varje kommande händelse ska ha källa och giltig status."""
    p = "klimatmodeller/oversikt.json"
    if not os.path.exists(os.path.join(W, p)): fel("klimatmodeller/översikt", "oversikt.json saknas"); return
    O = las(p); ids = {sp["id"] for sp in O.get("spar", [])}
    for sp in O.get("spar", []):
        for x in sp.get("steg", []):
            v = f"klimatmodeller/översikt {sp['namn']}/{x.get('namn')}"
            if x.get("status") not in {"klar", "pågår", "kommande"}: fel(v, f"okänd status {x.get('status')}")
            if not str(x.get("kalla", "")).startswith("http"): fel(v, "saknar källa")
            text_regler(v, x.get("text", ""))
        st = [x["status"] for x in sp.get("steg", [])]
        if st != sorted(st, key=["klar", "pågår", "kommande"].index): varn(f"klimatmodeller/översikt {sp['namn']}", f"stegen står inte i ordningen klar → pågår → kommande: {st}")
    for f in O.get("framat", []):
        v = f"klimatmodeller/framåt {f.get('datum')} {f.get('kort')}"
        if f.get("spar") not in ids: fel(v, f"okänt spår {f.get('spar')}")
        if not giltigt_datum(f.get("datum")): fel(v, "ogiltigt datum")
        elif f["datum"] > IDAG and not f.get("plan"): fel(v, "ligger i framtiden men är inte märkt som plan")
        if not str(f.get("kalla", "")).startswith("http"): fel(v, "saknar källa")
        if not f.get("nar"): fel(v, "saknar 'nar' (tidsuppgiften som källan ger)")


def scenariodiagram():
    """R10: siffror i diagram räknas om från källdatan i Python och stäms av mot det publicerade
    (grafvärden i avsnitt 3 var fel: årtal, enhet, antal). Kontrollerar klimatmodeller/scenarier.json."""
    import csv
    p = os.path.join(W, "klimatmodeller", "scenarier.json")
    if not os.path.exists(p): fel("klimatmodeller/diagram", "scenarier.json saknas – kör klimatmodeller/scenarier.py"); return
    D = json.load(open(p, encoding="utf-8"))
    rader = list(csv.DictReader(open(os.path.join(W, "klimatmodeller", "data", "cmip7_gsat_markers.csv"), encoding="utf-8")))
    med = {r["scenario"].split(" - ")[0]: float(r["value"]) for r in rader if r["year"] == "2100" and "Median" in r["variable"]}
    kod = {"VL": "Very Low", "LN": "Low-to-Negative", "L": "Low", "ML": "Medium-to-Low", "HL": "High-to-Low", "M": "Medium", "H": "High"}
    # samma värden som graf 12 i avsnitt 1 (publicerad oktober 2026)
    publicerat = {"H": 3.4, "M": 2.8, "HL": 2.7, "ML": 2.2, "L": 1.6, "LN": 1.5, "VL": 1.4}
    if len(D["scenarier"]) != 7: fel("klimatmodeller/diagram", f"ska ha 7 scenarier, har {len(D['scenarier'])} (R9)")
    for sc in D["scenarier"]:
        v = f"klimatmodeller/diagram/{sc['kod']}"
        kalla = med.get(kod[sc["kod"]])
        if kalla is None or abs(kalla - sc["ar2100"]) > 0.006: fel(v, f"2100-värdet {sc['ar2100']} stämmer inte med källdatan {kalla} (R10)")
        if round(sc["ar2100"] + 1e-9, 1) != publicerat[sc["kod"]]: fel(v, f"avrundat {round(sc['ar2100'], 1)} °C skiljer sig från avsnitt 1:s graf {publicerat[sc['kod']]} °C (R10)")
        if not (sc["p33_2100"] <= sc["ar2100"] <= sc["p67_2100"]): fel(v, "medianen ligger utanför 33–67 % (R10)")
    obs = D["observerat"]
    if obs[-1][0] >= int(IDAG[:4]): fel("klimatmodeller/diagram", "observerat innehåller innevarande (ofullständiga) år (R4)")
    bas = [o[1] for o in obs if 1850 <= o[0] <= 1900]
    if abs(sum(bas) / len(bas)) > 0.005: fel("klimatmodeller/diagram", "observerat är inte räknat mot 1850–1900 (medel ≠ 0) (R10)")


# ---------- Gruvkartan ----------
def gruvkartan():
    D = las("gruvkartan/data.json")
    P = D["platser"]
    ids = [p["id"] for p in P]
    for d in {i for i in ids if ids.count(i) > 1}: fel("gruvkartan", f"id förekommer flera gånger: {d}")
    if D["antal_koncessioner"] != sum(len(p["koncessioner"]) for p in P): fel("gruvkartan", "antal_koncessioner stämmer inte med summan")
    for p in P:
        v = f"gruvkartan/{p['id']}"
        if p["fas"] not in FASER: fel(v, f"okänd fas {p['fas']}")
        if not (55.0 <= p["lat"] <= 69.2 and 10.8 <= p["lon"] <= 24.3): fel(v, f"koordinat utanför Sverige {p['lat']},{p['lon']}")
        if p.get("ha", 0) < 0: fel(v, "negativ yta")
        if p.get("mt") is not None and (not isinstance(p["mt"], (int, float)) or p["mt"] < 0): fel(v, f"orimlig malmmängd {p['mt']}")
        if p.get("arne") and not 293 <= int(p["arne"]) <= 308: fel(v, f"sidnummer {p['arne']} utanför bilaga 2 (s. 293–308)")
        # R7: bedömd fas utan källa (Garpenbergs obelagda påstående, Gruvkartan nov 2026)
        if p["fas"] != "ejbedomd" and not p.get("kallor") and not p.get("arne"): fel(v, "bedömd fas men ingen källa (R7)")
        # R8: dubbla händelser (kommande händelser visades två gånger, Gruvkartan nov 2026)
        hk = [(h.get("datum"), h.get("text")) for h in p.get("handelser", [])]
        if len(hk) != len(set(hk)): fel(v, "samma händelse finns flera gånger (R8)")
        for h in p.get("handelser", []):
            if not giltigt_datum(h.get("datum")): fel(v, f"händelse med ogiltigt datum {h.get('datum')}")
            elif h["datum"] > IDAG and not h.get("plan"): fel(v, f"händelse i framtiden utan plan-märkning: {h['datum']}")
        for k in p["koncessioner"]:
            for f in ("ansokt", "beslut", "giltig_till"):
                if k.get(f) and not giltigt_datum(k[f]): fel(v, f"{k['namn']}: ogiltigt {f}")
        for k in ("text", "konflikt"): text_regler(v, p.get(k), kraver_datum=True)
    # R9: antal i en lista ska stämma med källans antal (G12 visade 26 av bokens 28; fliken visade 29, nov 2026)
    arne = {p.get("arne_grupp") or p["id"] for p in P if p.get("arne")}
    if len(arne) != 28: fel("gruvkartan", f"Arne Müllers lista ska ha 28 projekt, har {len(arne)} (R9)")


# ---------- byggda sidor ----------
class Lankar(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(); self.lankar, self.ids, self.titlar = [], set(), 0
    def handle_starttag(self, t, a):
        a = dict(a)
        if "id" in a: self.ids.add(a["id"])
        if t == "a" and a.get("href"): self.lankar.append(a["href"])
        if t in ("img", "script", "link") and (a.get("src") or a.get("href")): self.lankar.append(a.get("src") or a.get("href"))
        if t == "title": self.titlar += 1


def sidor():
    for sida in ("index.html", "avsnitt/index.html", "gruvkartan/index.html", "amoc/index.html", "klimatmodeller/index.html"):
        p = os.path.join(W, sida)
        if not os.path.exists(p):
            (varn if sida.startswith("klimat") else fel)(sida, "finns inte – kör bygg.py"); continue
        s = open(p, encoding="utf-8").read()
        for k in ("<!--HEAD-->", "<!--SIDHUVUD-->", "<!--SIDFOT-->", "/*DATA*/null", "{ROOT}"):
            if k in s: fel(sida, f"platshållaren {k} är kvar")
        m = re.search(r"const DATA = (.*?);\n", s)
        if m:
            try: json.loads(m.group(1).replace("<\\/", "</"))
            except json.JSONDecodeError as e: fel(sida, f"inbäddad data är inte giltig JSON: {e}")
        lp = Lankar(); lp.feed(s)
        if lp.titlar != 1: fel(sida, "ska ha exakt en <title>")
        if '<html lang="sv">' not in s: fel(sida, "saknar lang=sv")
        for u in lp.lankar:
            if u.startswith(("http", "mailto:", "#", "data:", "${")) or "${" in u: continue
            mål = os.path.normpath(os.path.join(os.path.dirname(p), urllib.parse.unquote(u.split("#")[0])))
            if not os.path.exists(mål): fel(sida, f"trasig länk {u}")


# ---------- online: DOI mot Crossref ----------
def online():
    alla = []
    for p in ("amoc/studier.json", "klimatmodeller/cmip7.json", "klimatmodeller/tipmip_ipcc.json"):
        if os.path.exists(os.path.join(W, p)):
            alla += [(p, s) for s in las(p).get("studier", []) if s.get("doi")]
    print(f"Kollar {len(alla)} DOI mot Crossref …")
    for p, s in alla:
        d = re.sub(r"^https?://(dx\.)?doi\.org/", "", s["doi"])
        v = f"{p}/{s['id']}"
        try:
            req = urllib.request.Request(f"https://api.crossref.org/works/{urllib.parse.quote(d)}", headers={"User-Agent": "JordenSomVantar-validering/1.0"})
            m = json.load(urllib.request.urlopen(req, timeout=30))["message"]
        except urllib.error.HTTPError as e:
            if e.code != 404:
                varn(v, f"DOI {d} gav HTTP {e.code} hos Crossref"); continue
            try:  # t.ex. Zenodo-DOI:er finns hos DataCite, inte Crossref
                req = urllib.request.Request(f"https://api.datacite.org/dois/{urllib.parse.quote(d)}", headers={"User-Agent": "JordenSomVantar-validering/1.0"})
                a = json.load(urllib.request.urlopen(req, timeout=30))["data"]["attributes"]
                m = {"title": [(a.get("titles") or [{}])[0].get("title", "")], "issued": {"date-parts": [[a.get("publicationYear")]]}}
            except Exception:
                fel(v, f"DOI {d} finns varken hos Crossref eller DataCite"); continue
        except Exception as e:
            varn(v, f"kunde inte nå Crossref: {e}"); continue
        m = m if isinstance(m, dict) else {}
        titel = (m.get("title") or [""])[0]
        if s.get("titel") and titel:
            lik = difflib.SequenceMatcher(None, s["titel"].lower(), re.sub(r"<[^>]+>", "", titel).lower()).ratio()
            if lik < 0.8: fel(v, f"titeln stämmer inte med Crossref ({lik:.2f}): '{titel}'")
        aut = m.get("author") or []
        if aut and s.get("forfattare") and s.get("typ") not in ("rapport",):
            f = s["forfattare"]; n = len(aut); fam = (aut[0].get("family") or aut[0].get("name") or "").lower()
            if n >= 3 and "et al." not in f: fel(v, f"Crossref har {n} författare – ska vara '{aut[0].get('family')} et al.' (R5)")
            if n == 2 and "&" not in f: fel(v, f"Crossref har 2 författare – ska vara 'A & B' (R5)")
            if n == 1 and ("et al." in f or "&" in f): fel(v, "Crossref har 1 författare (R5)")
            if fam and fam.split()[-1] not in f.lower() and fam not in f.lower(): varn(v, f"förstaförfattaren hos Crossref är '{aut[0].get('family')}' (R5)")
        år = {int(x) if x else None for x in [(m.get(k) or {}).get("date-parts", [[None]])[0][0] for k in ("published-online", "published-print", "issued", "published")]} - {None}
        if år and s.get("ar") not in år: fel(v, f"år {s.get('ar')} stämmer inte med Crossref {sorted(år)}")
        time.sleep(0.2)


def main():
    for f in (avsnitt, amoc, klimatmodeller, gruvkartan, sidor):
        try: f()
        except Exception as e: fel(f.__name__, f"kontrollen kraschade: {e!r}")
    if "--online" in sys.argv: online()
    for v in VARN: print("VARNING", v)
    for f in FEL: print("FEL    ", f)
    print(f"\n{len(FEL)} fel, {len(VARN)} varningar")
    sys.exit(1 if FEL else 0)


if __name__ == "__main__":
    main()
