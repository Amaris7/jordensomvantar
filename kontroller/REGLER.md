# Regler från tidigare fel

Varje regel här kommer från ett fel som faktiskt har hänt, i podden eller på sajten. Felen är hämtade ur arbetet med avsnitt 1–3 och sajten, oktober–november 2026. Om en regel går att kontrollera automatiskt finns den i `validera.py` (R-nummer) eller i `tester/test_tidigare_fel.py` (U-nummer). **När ett nytt fel hittas läggs en ny regel till här och i kontrollerna.**

## Innehåll och källor (`kontroller/validera.py`)

| Regel | Felet som hände | Kontroll |
|---|---|---|
| **R1** | "m.fl." i stället för "et al." i källrader (avsnitt 2) | Fel om "m.fl." finns i någon text |
| **R2** | För säkra formuleringar: "Ingen nettokyla" när rapporten sa *osannolikt*, "svalare somrar" när den sa *måttligt* (avsnitt 2, graf G2) | Varning vid absoluta ord (aldrig, säkert, bevisar, utesluter …). Kontrollera mot källans sannolikhetsord |
| **R3** | En siffra utan osäkerhet: −51 % utan ±8 och utan metod (avsnitt 2) | Varning när en mening har en procentsats men inget spann eller osäkerhetsord |
| **R4** | "Världssnitt i dag ca 0,6 %" gällde egentligen omkring 2010 (avsnitt 3, graf G3) | Varning när "i dag" eller "just nu" står med en siffra men utan årtal |
| **R5** | Fel författarform: "Swingedouw & Houssais" i stället för *et al.*, "Li et al." i stället för *Li & Liu* (avsnitt 2) | Formen kontrolleras alltid. Med `--online` jämförs antalet författare med Crossref |
| **R6** | Preprints som inte var märkta som ej granskade (van Westen 2024 i avsnitt 2; två TIPMIP-förtryck på sajten) | Fel om en DOI eller URL från arXiv, EGUsphere, Research Square med flera inte har typen `preprint` |
| **R7** | Ett obelagt påstående om Garpenberg, och 8 gruvor i drift helt utan källa (Gruvkartan) | Fel om en plats har en bedömd fas utan källa |
| **R8** | Kommande händelser visades två gånger (Gruvkartan) | Fel om samma händelse finns flera gånger |
| **R9** | Grafen G12 visade 26 av bokens 28 projekt (avsnitt 3), och fliken visade 29 (sajten) | Arne Müllers lista ska ge exakt 28 projekt |
| **R10** | Siffror i grafer som inte stämde med källan: årtal, en delserie som inte var markerad, ett felaktigt antal (avsnitt 3, graferna G3, G9 och G12) | Diagrammens värden (CMIP7-scenarierna och RAPID-mätningarna) räknas om från källdatan i Python och stäms av mot avsnitt 1:s publicerade graf. Medianen ska ligga inom 33–67 %, och observationerna ska vara räknade mot 1850–1900 |
| – | Fel årtal, fel boktitel och fel sidnummer (avsnitt 3, graferna G3, G9 och G10) | Sidnumren ska ligga inom bokens bilaga. Med `--online` jämförs titel och år med Crossref eller DataCite |
| – | Ett datum i framtiden presenterat som ett faktum | Fel om ett datum ligger efter i dag utan att vara märkt som plan |

## Sajten (`tester/test_tidigare_fel.py`)

| Test | Felet som hände |
|---|---|
| **U1** | Flikarna i Gruvkartan doldes inte, så alla vyer syntes samtidigt |
| **U2** | Kartans ram klippte bort norra Sverige |
| **U3** | Dubbla rader i händelselistorna |
| **U4** | Fel antal projekt i Arne Müllers lista |
| **U5** | Ett långt ord ("bearbetningskoncessioner") gjorde Gruvkartan för bred på mobil |
| **U6** | Preprints syntes inte som ej granskade |
| **U7** | Startbilden skalade inte upp på breda skärmar |
| **U9** | AMOC-diagrammets skript hamnade i stilmallen och ritades aldrig, utan något felmeddelande |
| **U10** | Siffror i diagramtext ska komma från datan, inte skrivas för hand |
| **U11** | Menyn och Gruvkartans flikar krävde sidledsscroll på mobil, vilket inte var tydligt (påpekat av Samira). Nu menyknapp och flikväljare; ingen flikrad får vara bredare än sin yta i någon bredd |
| **U12** | Många förkortningar på Klimatmodellerna förklarades inte, till exempel DECK, ESGF och AFT (påpekat av Samira). Nu en ordlista med förklaring vid hovring eller tryck; varje förkortning i texten måste finnas i ordlistan |
| **U13** | Diagrammen överst på AMOC och Klimatmodellerna höll kvar sin bredd när fönstret blev smalare, så sidan blev bredare än skärmen (hittades av testet för U12) |
| **U14** | Sverigekartan på Gruvkartan hade fel form: en enkel platt projektion gjorde Norrbotten för brett och Götaland för smalt (påpekat av Samira). Nu SWEREF 99 TM; avstånden mellan städer på kartan måste stämma med verkligheten inom 2 %. Tillgänglighetstestet körs nu också i alla fyra temalägen (Auto ljust/mörkt, Papper och Natt mot systemets inställning) |
| **U15** | Avsnitten gick inte att klicka på och poddlänkarna syntes inte, eftersom länkarna i innehall/avsnitt.json var tomma (påpekat av Samira). Nu leder bild och rubrik till YouTube, varje kort har 'Se på YouTube' och 'Lyssna på avsnittet', och poddens plattformar listas på startsidan, avsnittssidan och i sidfoten. Valideringen varnar för varje tom länk |
| **U8** | Temaknappens namn för skärmläsare stämde inte med den synliga texten (hittades av tillgänglighetstestet) |

## Regler som inte går att automatisera, utan kontrolleras för hand

- **Läs primärkällan**, inte en sekundärkälla. Gå till studien bakom en siffra i en rapport. Felet som hände: påståendet att Rahmstorf myntade "cold blob" gick inte att belägga.
- **Tolka inte en tabell som en beskrivning.** "1972: 0,40 %" var en beskrivning av en hel period, inte ett tabellvärde (avsnitt 3, G3). Använd tabellvärden med rätt årtal.
- **Säg vad en serie omfattar.** Stapeln för 1901–1910 räknade bara järnmalm (G9). Om en del av serien saknas eller avgränsas ska det stå i fotnoten.
- **Visa forskningsläget balanserat**, inte en enda studie (avsnitt 2, en tidigare version av graf H2).
- **Säg vad som inte gick att verifiera**, öppet på sidan (fältet `ej_verifierat`).
- **Lägg inte egna fakta i frågor** utan att ha kontrollerat dem ("kollaps för 20 000 år sedan", avsnitt 2).
