"""Kollar att alla externa länkar (källor, DOI, bolagssidor) fortfarande fungerar.

    python kontroller/externa_lankar.py

Läser länkarna ur de byggda sidorna och datafilerna. Skriver kontroller/lankrapport.md.
Avslutar med felkod 1 om någon länk är borta (404/410) eller inte går att nå alls.
Många sajter spärrar automatiska kontroller (403/429) – de räknas som varningar, inte fel.
"""
import concurrent.futures, json, os, re, sys, urllib.request, urllib.error, datetime

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = {"User-Agent": "Mozilla/5.0 (JordenSomVantar lankkontroll)"}


def alla_lankar():
    u = set()
    for rot, _, filer in os.walk(W):
        if any(x in rot for x in ("/tester", "/.git", "/node_modules", "gamla versioner", "/mallar")): continue
        for f in filer:
            if f.endswith((".html", ".json")) and f not in ("forslag.json",):
                s = open(os.path.join(rot, f), encoding="utf-8", errors="ignore").read()
                u |= set(re.findall(r'https?://[^\s"\'<>)\\\]`]+', s))
    return sorted(x.rstrip(".,;") for x in u if "localhost" not in x and "${" not in x)


def kolla(u):
    for metod in ("HEAD", "GET"):
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, headers=UA, method=metod), timeout=25)
            return u, r.status, ""
        except urllib.error.HTTPError as e:
            if metod == "HEAD" and e.code in (400, 403, 405, 429, 500, 501): continue
            return u, e.code, ""
        except Exception as e:
            if metod == "HEAD": continue
            return u, 0, str(e)[:80]


def main():
    L = alla_lankar()
    print(f"Kollar {len(L)} externa länkar …")
    with concurrent.futures.ThreadPoolExecutor(12) as ex:
        res = list(ex.map(kolla, L))
    borta = [r for r in res if r[1] in (404, 410) or r[1] == 0]
    sparr = [r for r in res if r[1] in (401, 403, 429) or (r[1] >= 500)]
    rad = [f"# Länkkontroll {datetime.date.today()}", "", f"{len(L)} länkar: {len(L) - len(borta) - len(sparr)} fungerar, {len(sparr)} spärrar kontroller, {len(borta)} borta.", ""]
    rad += ["## Borta (måste rättas)", ""] + [f"- {u} → {s or fel}" for u, s, fel in borta] + [""]
    rad += ["## Spärrar automatisk kontroll (kolla för hand vid behov)", ""] + [f"- {u} → {s}" for u, s, _ in sparr]
    open(os.path.join(W, "kontroller", "lankrapport.md"), "w", encoding="utf-8").write("\n".join(rad))
    print("\n".join(rad[:3 + len(borta) + 4]))
    sys.exit(1 if borta else 0)


if __name__ == "__main__":
    main()
