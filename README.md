# Jorden som väntar – webbsidan

Allt som hör till sajten ligger i den här mappen: sidorna, datan, byggskripten, kontrollerna och testerna. Du kan flytta och ändra allt fritt. Skripten hittar varandra relativt till mappen.

Sajten är **statisk**. `bygg.py` sätter ihop färdiga HTML-filer där datan är inbakad. Det finns ingen server och ingen databas, och allt fungerar på GitHub Pages.

## Sidor

| Sida | Fil | Byggs från |
|---|---|---|
| Startsida | `index.html` | `mallar/start.html` |
| Avsnitt | `avsnitt/index.html` | `mallar/avsnitt.html` + `innehall/avsnitt.json` |
| Gruvkartan | `gruvkartan/index.html` | `gruvplaner/mall.html` + `gruvkartan/data.json` (skrivs av `gruvplaner/bygg.py`) |
| AMOC | `amoc/index.html` | `mallar/amoc.html` + `amoc/studier.json` + `amoc/rapid.json` (diagrammet, skapas av `python amoc/rapid.py` från `amoc/data/moc_transports.nc`, kräver netCDF4) |
| Klimatmodellerna | `klimatmodeller/index.html` | `mallar/klimatmodeller.html` + `klimatmodeller/cmip7.json` + `klimatmodeller/tipmip_ipcc.json` + `klimatmodeller/scenarier.json` (diagrammet, skapas av `python klimatmodeller/scenarier.py` från källdatan i `klimatmodeller/data/`) |

Gemensamt för alla sidor:
- `assets/sajt.css` innehåller paletten (Papper = ljust tema, Natt = mörkt tema).
- `assets/sajt.js` styr temaknappen.
- `assets/fonts/` innehåller Newsreader som woff2, med bara latinska och svenska tecken.
- `mallar/head.html`, `sidhuvud.html` och `sidfot.html` är delarna som återkommer på varje sida.

## Mappar

| Mapp | Innehåll |
|---|---|
| `mallar/` | Sidmallarna. Ändra utseende och text här |
| `innehall/` | Avsnitten och deras länkar |
| `gruvplaner/` | Gruvkartan: `projekt.json` (kurerad data: fas, text, händelser, källor), `bygg.py` (hämtar Bergsstatens register), `mall.html`, `data/` (registret) |
| `kontroller/` | `validera.py`, `nya_studier.py`, `externa_lankar.py`, `REGLER.md`, `genomgangar/` (underlag från källgenomgångarna) |
| `tester/` | Funktionstester, tester av tidigare fel, tillgänglighet, utseende |
| `.github/workflows/` | Automatisk kontroll och publicering på GitHub |

## Arbetsgång

Installera en gång: `pip install -r requirements.txt` och `python -m playwright install chromium`. Bygg- och valideringsskripten behöver inget utöver Python.

1. **Ändra data eller mallar.**
2. **Kör allt:** `kontroller/kontrollera_allt.sh`. Det bygger, validerar och testar.
   Var för sig:
   - `python bygg.py` bygger sajten.
   - `python kontroller/validera.py` kontrollerar datan. Lägg till `--online` för att också kontrollera varje DOI mot Crossref och DataCite.
   - `python -m pytest tester/ -q` kör testerna.
3. **Pusha till GitHub.** GitHub Actions kör samma kontroller och publicerar bara om allt går igenom.

### Gruvkartan
`python gruvplaner/bygg.py` hämtar registret och bygger om sajten. Nya koncessioner märks som "Ny". Lägg till fas, text och källa i `gruvplaner/projekt.json`. Varje bedömd fas måste ha en källa, annars stoppar valideringen. Registret hämtas också automatiskt varje måndag.

### Nya studier (görs för hand)
1. `python kontroller/nya_studier.py --dagar 60` söker i OpenAlex och skriver förslag till `kontroller/forslag.md`.
2. Välj ut, läs och verifiera varje studie mot originalet. Det här steget kan Claude göra åt dig.
3. Lägg till studien i `amoc/studier.json` eller `klimatmodeller/*.json`, med `"verifierad": true`, och sätt `"ny": true` om den är ny.
4. Kör `kontrollera_allt.sh` och pusha.

### Tester

| Fil | Vad |
|---|---|
| `test_sajt.py` | Alla sidor laddar utan fel på dator och mobil, länkar och bilder fungerar, siffrorna på sidorna stämmer med datan (räknas om i Python), filter och sökning fungerar, sidvikten håller sig under en gräns |
| `test_tidigare_fel.py` | Ett test per fel som har hänt tidigare (se `kontroller/REGLER.md`) |
| `test_tillganglighet.py` | Kontroll med axe-core enligt WCAG 2.1 AA i ljust och mörkt tema: kontrast, namn för skärmläsare, etiketter |
| `test_utseende.py` | Jämför skärmbilder med godkända referensbilder och fångar oavsiktliga ändringar i utseendet. Körs bara lokalt. Efter en avsiktlig ändring: `UPPDATERA_REFERENS=1 python -m pytest tester/test_utseende.py` |

Länkkontrollen (`kontroller/externa_lankar.py`) körs automatiskt den första varje månad och skriver `kontroller/lankrapport.md`.

### Ny bevakningssida
1. Kopiera `mallar/amoc.html` och lägg data i en ny mapp.
2. Lägg till en rad i `bygg.py`.
3. Lägg till en länk i `mallar/sidhuvud.html` och `mallar/sidfot.html` och en rad i länklistan i `mallar/start.html`.
4. Lägg till kontroller i `validera.py` och ett test i `tester/`.

## GitHub Pages
1. Skapa ett repo och lägg upp hela den här mappen som roten.
2. Gå till Settings → Pages och välj Source: **GitHub Actions**.
3. För en egen adress, till exempel jordensomvantar.se: lägg en fil `CNAME` med adressen och peka DNS enligt GitHubs instruktion.
