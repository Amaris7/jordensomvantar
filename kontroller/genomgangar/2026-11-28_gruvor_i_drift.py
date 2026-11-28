import json
Q3B = {"titel":"Boliden, Interim Report for the third quarter of 2026 (PDF, s. 2, 7, 32–34)","url":"https://mb.cision.com/Main/997/4417242/4345878.pdf","datum":"2026-10-29"}
MRB = {"titel":"Boliden, Mineral Resources and Mineral Reserves 2025 (pressmeddelande)","url":"https://news.cision.com/boliden/r/mineral-resources-and-mineral-reserves-2025,c4301196","datum":"2026-02-03"}
AREA = {"titel":"Boliden, The Boliden Area (bolagets webbsida, odaterad, innehåller 2025-siffror; läst 2026-11-28)","url":"https://www.boliden.com/operations/mines/boliden-area","datum":""}
LQ3 = {"titel":"LKAB, Delårsrapport tredje kvartalet 2026 (PDF, s. 2 och 7)","url":"https://mb.cision.com/Main/11419/4416202/4342727.pdf","datum":"2026-10-28"}
LAR = {"titel":"LKAB, Års- och hållbarhetsredovisning 2025 (PDF)","url":"https://lkab.com/wp-content/uploads/2026/03/LKAB_Ars-hallbarhetsredovisning-2025.pdf","datum":"2026-03-26"}
lkab_prod = "Uppgift per gruva saknas i källan. Hela LKAB: 44,9 Mt bruten råmalm (magnetit och hematit, inklusive sidoberg) 2025, fördelat på Kiruna, Malmberget och Svappavaara."
d = {"genomgang_datum":"2026-11-28","gruvor":[
 {"id":"aitik","i_drift":True,
  "belagg":"Bolidens kvartalsrapport för Q3 2026 (29 oktober 2026) redovisar 10 272 kt anrikad malm från Aitik under kvartalet och höjer prognosen för anrikad volym 2026 till 42 Mt. Malmen bryts i huvuddagbrottet Aitik och satellitbrottet Liikavaara.",
  "produktion":"Cirka 39 Mt malm bruten 2025 (inklusive Liikavaara); 39 Mt anrikad 2025.",
  "kallor":[{"titel":"Boliden, Summary Report Mineral Resources and Mineral Reserves 2025, Aitik (avsnitt 3.1)","url":"https://www.boliden.com/4900d4/globalassets/operations/exploration/mineral-resources-and-mineral-reserves-pdf/2025/mineral-resources-and-mineral-reserves-aitik-2025-12-31.pdf","datum":"2026-01-26"},MRB,Q3B],
  "osakert":"Datum 2026-01-26 för Aitikrapporten är PDF-filens skapandedatum; rapportens effektiva datum är 2025-12-31. Liikavaara ingår i Aitiks siffror."},
 {"id":"kiirunavaara","i_drift":True,
  "belagg":"LKAB:s delårsrapport för Q3 2026 (28 oktober 2026) beskriver brytning i underjordsgruvan i Kiruna med huvudnivå 1 365 meter och säger att god produktion upprätthållits trots bergtekniska utmaningar i Kirunagruvan. En tidigare aviserad stängning av ett förädlingsverk begränsades till ett förlängt underhållsstopp.",
  "produktion":lkab_prod,
  "kallor":[LQ3,LAR],
  "osakert":"Ingen siffra för bruten malm i enbart Kiirunavaara hittades i LKAB:s årsredovisning eller Q3-rapporten. Gruvan har bergtekniska utmaningar under 2026, men inget stopp."},
 {"id":"malmberget","i_drift":True,
  "belagg":"LKAB:s delårsrapport för Q3 2026 (28 oktober 2026) anger att Malmbergets underjordsgruva består av ett 20-tal malmkroppar, varav drygt tio bryts för närvarande. Ett nytt sovringsverk byggs i Malmberget.",
  "produktion":lkab_prod,
  "kallor":[LQ3,LAR],
  "osakert":"Ingen siffra för bruten malm i enbart Malmberget hittades."},
 {"id":"svappavaara","i_drift":True,
  "belagg":"LKAB:s delårsrapport för Q3 2026 (28 oktober 2026) anger att malm i Svappavaara bryts i Leveäniemi dagbrottsgruva. Gruvberget nämns inte som brytningsplats. I årsredovisningen 2025 redovisas Gruvberget bland projekt utan mineralreserver.",
  "produktion":lkab_prod,
  "kallor":[LQ3,LAR],
  "osakert":"Avvikelse: bara Leveäniemi är i drift enligt LKAB. Gruvberget bryts inte och har bara mineraltillgångar, inga mineralreserver, per 31 december 2025. Kartans post 'Gruvberget och Leveäniemi' bör därför justeras. Ingen siffra för bruten malm i enbart Svappavaara hittades."},
 {"id":"garpenberg","i_drift":True,
  "belagg":"Driften är i gång men reducerad. Efter onormal seismisk aktivitet 14 mars 2026 stoppades all produktion till slutet av april. Sedan dess ökar produktionen gradvis från malmkroppar som inte direkt drabbades; Q3 2026 anrikades 356 kt. Övre delen av Lappberget väntas inte brytas under 2026.",
  "produktion":"Cirka 3,6 Mt malm anrikad 2025. Prognos för anrikad volym: 1,5 Mt 2026 och 2,3 Mt 2027.",
  "kallor":[{"titel":"Boliden, Consequences of abnormal seismic activity at the Garpenberg mine (pressmeddelande)","url":"https://investors.boliden.com/en/press/consequences-abnormal-seismic-activity-garpenberg-mine-2437669","datum":"2026-03-25"},Q3B,MRB],
  "osakert":"Siffran för 2025 gäller anrikad malm, inte bruten. Den uppgår till 3 585 kt, summan av kvartalen i Q3-rapporten för 2026. Garpenberg har ett tillfälligt delstopp och reducerad produktion under 2026."},
 {"id":"kristineberg","i_drift":True,
  "belagg":"Bolidens rapport om mineralreserver per 31 december 2025 anger att produktionen pågått oavbrutet sedan 1940 och nu sker från Kristineberg och Rävliden. Upptrappningen av Rävliden förlänger gruvans livslängd till 2037. Bolidenområdets anrikning var stabil under Q3 2026.",
  "produktion":"335 kt malm bruten i Kristineberg och 116 kt i Rävliden 2025, totalt cirka 0,45 Mt. Produktionstakten anges till 500–600 kt per år.",
  "kallor":[{"titel":"Boliden, Summary Report Mineral Resources and Mineral Reserves 2025, Kristineberg (avsnitt 3.1, tabell 14–15)","url":"https://www.boliden.com/4900d3/globalassets/operations/exploration/mineral-resources-and-mineral-reserves-pdf/2025/mineral-resources-and-mineral-reserves-kristineberg-2025-12-31.pdf","datum":"2026-01-26"},AREA,Q3B],
  "osakert":"Q3-rapporten för 2026 redovisar bara hela Bolidenområdet, inte enskilda gruvor. Datum 2026-01-26 är PDF-filens skapandedatum. Siffran för december 2025 i tabellen är preliminär för anrikad malm."},
 {"id":"renstrom","i_drift":True,
  "belagg":"Bolidens rapport om mineralreserver per 31 december 2025 anger att produktionen pågått oavbrutet sedan 1948. Gruvans planerade produktion täcks av koncessioner giltiga till 2035 och 2039. En ansökan om att höja tillståndet från 520 till 750 kt per år inleddes 2025. Bolidenområdets anrikning var stabil under Q3 2026.",
  "produktion":"489,3 kt malm producerad 2025, cirka 0,49 Mt.",
  "kallor":[{"titel":"Boliden, Summary Report Mineral Resources and Mineral Reserves 2025, Renström (avsnitt 3.1 och 3.6)","url":"https://www.boliden.com/4900d3/globalassets/operations/exploration/mineral-resources-and-mineral-reserves-pdf/2025/mineral-resources-and-mineral-reserves-renstrom-2025-12-31.pdf","datum":"2026-01-26"},AREA,Q3B],
  "osakert":"Ingen uppgift om nedläggning hittades. Q3-rapporten för 2026 redovisar bara hela Bolidenområdet. Två Petiknäs-koncessioner som täcker ytinfrastruktur löpte ut 2026-10-22; produktionen sker enligt rapporten inom Renström K nr 1 och 2. Jag har inte kontrollerat om Petiknäs-koncessionerna förlängts."},
 {"id":"kankberg","i_drift":True,
  "belagg":"Bolidens webbsida (2025-siffror) anger att Bolidenområdet idag har underjordsgruvorna Renström, Kristineberg och Kankberg. Pressmeddelandet om mineralreserver 3 februari 2026 anger att Kankberg stod för den största ökningen av reserver i området. Ingen uppgift om nedläggning hittades.",
  "produktion":"Siffra för 2025 saknas. 2024 bröts 455 kt malm, enligt rapporten per 31 december 2024.",
  "kallor":[AREA,MRB,{"titel":"Boliden, Summary Report Resources and Reserves 2024, Kankberg (avsnitt 3.1)","url":"https://www.boliden.com/490349/globalassets/operations/exploration/mineral-resources-and-mineral-reserves-pdf/2024/resources-and-reserves-kankberg-2024-12-31.pdf","datum":"2025-02-03"},Q3B],
  "osakert":"Rapporten för 2025 (…/2025/mineral-resources-and-mineral-reserves-kankberg-2025-12-31.pdf) gav 404 vid genomgången och kunde inte läsas. Det finns ingen gruvspecifik källa från 2026; status bygger på Bolidens webbsida och områdessiffrorna i Q3-rapporten. Två koncessioner, Östra Åkulla nr 1 och Åkulla K nr 1, löpte ut 2026-02-05 och Boliden avsåg att söka förlängning. Jag har inte kontrollerat utfallet hos Bergsstaten."}
]}
p="/Users/samiraariadad/Documents/Jordensomväntar/Webbsida/gruvplaner_kallor_drift.json"
with open(p,"w",encoding="utf-8") as f: json.dump(d,f,ensure_ascii=False,indent=2)
json.load(open(p,encoding="utf-8")); print("ok")
