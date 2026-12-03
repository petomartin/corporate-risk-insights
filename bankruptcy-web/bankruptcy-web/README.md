# Vállalati elemző · v3.1 (felületfrissítés)

Vue 3 + TypeScript + Vite. A frontend külön mappában marad a Python-projekttől.
Ez a teljes webes forrás. A v3.1 csak a felületet érinti: a bankruptcy-dss Python-projekt, az API és a modellek változatlanok.

## Frissítés és indítás Windows alatt

1. Állítsd le a korábbi webes fejlesztőszervert és a Python API-t (Ctrl+C).
2. A régi bankruptcy-web mappát nevezd át például bankruptcy-web-v2-mentes névre.
3. A csomag bankruptcy-web mappáját tedd a régi helyére; ezt nyisd meg WebStormban.
4. A bankruptcy-dss projektben nincs teendő.
5. A bankruptcy-dss termináljában indítsd az API-t:

```powershell
.\.venv\Scripts\python.exe scripts/14_web_api.py
```

6. A bankruptcy-web termináljában (Node.js 22.18+):

```powershell
npm ci
npm run dev
```

A terminálban megjelenő címet nyisd meg (alapesetben http://127.0.0.1:5173).
Mindkét terminált hagyd futni. A v3 önmagában nem igényel újratanítást.
Ha hiányoznak a modellek, lásd a Python-frissítés TELEPITES.md fájlját.

## Új elemzés
Az elemzés háromlépéses, vezetett folyamat (lépésjelző a lap tetején; a már elért lépések visszanyithatók):

1. **Adatok** – válassz modellt a modellkártyák közül (teszt AP/F1 látható), majd húzd a CSV-fájlt a feltöltőmezőre vagy tallózd ki. Sablon és példa letölthető. A „Segítség az adatokhoz” panel, a mutatószótár és (lengyel modellnél) a beszámolóadatokból számoló kalkulátor ugyanitt érhető el.
2. **Ellenőrzés** – fájlválasztás után a felület automatikusan elküldi a fájlt a helyi Python API /api/validate végpontjára (becslést nem készít, nem ment). A hibák és figyelmeztetések szűrhetők; a rekordsorszám a fejléc nélküli adatsor. Eltérő fejlécnél az „Oszlopok hozzárendelése” rész automatikusan kinyílik, az ismeretlen oszlopok kiemelve. Hozzárendelés után az „Ellenőrzés újra” gomb szükséges; addig a becslés nem indítható. A hozzárendelés csak átnevezés, nem számít át mértékegységet vagy mutatót.
3. **Eredmények** – hiba nélkül indítható a becslés (figyelmeztetések mellett is). Fájl-, modell- vagy hozzárendelés-változás érvényteleníti a korábbi ellenőrzést és eredményt.

Korlát: 2 MB, 1000 adatsor. Vessző, pontosvessző és tabulátor támogatott;
tizedesvessző pontosvesszős fájlban használható. A kérdőjel és az üres pénzügyi
mező a csődmodellnél hiányzó érték; tanítási medián pótolja. Teljesen üres sor nem becsülhető.
A tanítási minimum–maximumon túli érték figyelmeztetés; nem automatikusan hibás adat.
A formai megfelelés nem igazolja a mutatók számviteli helyességét vagy az általánosíthatóságot.

## Összehasonlítás, mentés, vállalati adatlap

- A többmodelles összehasonlítás az azonos benchmarkhoz tartozó elérhető csődmodelleket futtatja, azonos bemeneten. Saját validációs küszöbeik láthatók. A pontszámok nem átlagolhatók közvetlen csődvalószínűséggé. Az összehasonlítás CSV-ben letölthető.
- A költségfeladatnál a Ridge becslés és az előző évi arány továbbvitele szerepel.
- Az Elemzés mentése a kiválasztott egyetlen modell eredményét menti, az eredeti bemeneti CSV-vel, hozzárendeléssel, adatminőségi jelentéssel, csomagverziókkal és modellidőbélyeggel. Az összehasonlítás többi modelljét külön választással és mentéssel őrizheted meg.
- A mentések a Python-projekt analyses mappájában vannak. Újratanítás után sem számolódnak át. Biztonsági mentéshez ezt a mappát is őrizd meg.
- Az Elemzések és vállalatok oldalon megnyithatók, exportálhatók és visszamérhetők a mentések.
- A vállalati adatlap pontos company_id-egyezéssel kapcsol össze mentett megfigyeléseket. A hiányzó company_id helyett automatikusan adott sorszám nem vállalati azonosító, ezért ilyen sorokból nem készül vállalati előzmény.
- Csődfájlnál opcionális observation_date oszlopot adhatsz meg ÉÉÉÉ-HH-NN formátumban. Ha szerepel, minden sorban töltsd ki. A költségfeladat megfigyelési dátuma a filed mező.
- A dátum nélküli kockázati eredményeknél Nincs megadva látszik; a mentés időpontja nem helyettesíti a megfigyelést. Különböző modellek pontszámai nem egységes idősor.
- A mentett jelentés a böngésző nyomtatási párbeszédablakából PDF-ként menthető. Minden eredménysor szerepel benne, nem csak egy képernyőoldal.

## Visszamérés

Nyisd meg a mentett elemzést, és töltsd le a Tényadat-sablont.
Csőd: row, actual_class (0 vagy 1). Költség: row, target_year, actual_ratio
(arányként, például 0.65). A row a mentett eredmény rekordsorszáma, nem az eredeti
adathalmaz külső sorszáma. A még ismeretlen kimenetű sorokat töröld.
A tényadat a modell céljával egyező időszakra vonatkozzon.

A feltöltéskor a rendszer a mentett becsléseket méri vissza; nem tanít újra.
Megjelenik a lefedettség és a metrikák. Egyetlen valós osztály esetén AP/ROC AUC
nem számítható értelmes összehasonlításként, ezért ezek üresek.
A következő tényadatfájl felülírja a mentés korábbi visszamérését; az összes
jelenleg ismert tényadatot tartalmazza.

## Próba

A proba_csv mappában külön útmutató és célzott fájlok vannak az oszlop-hozzárendelés,
a hibalista, a vállalati előzmények és a visszamérés kipróbálására.

## Ellenőrzés és korlátok
`npm run build`: TypeScript-ellenőrzés (vue-tsc) + Vite production build. A v3.1 felületfrissítés vue-tsc ellenőrzése hibátlan.

A felületfrissítést valódi Python API-val, Chrome böngészőben végigpróbáltam a proba_csv fájljaival: helyes fájl becslése, hibás fájl (becslés letiltva), oszlop-hozzárendelés és újraellenőrzés (az 01 fájllal egyező pontszámok), mutatószámítás és átadás az ellenőrzéshez, költségbecslés, mentés, mentett elemzés megnyitása, visszamérés, vállalati előzmények és trend, modell-összehasonlítás, nyomtatási nézet, mobilnézet. A próbakörnyezetben csak a logisztikus és a Ridge modellcsomag volt betölthető; a teljes modellkészlettel (LightGBM, EBM, XGBoost) a saját gépen érdemes megismételni a próbát.

A rendszer helyi fejlesztési/bemutatási alkalmazás. A frontend a Vite proxyn
keresztül éri el a 127.0.0.1:8000 API-t; nincs felhasználói belépés vagy többfelhasználós hozzáférés.
A szótár a benchmarkokat dokumentálja, nem alakít át tetszőleges beszámolót
modellezhető adattá. A tajvani skála/transzformáció nem teljesen dokumentált;
nyers beszámolóadat nem helyettesíthető közvetlenül a bemenetébe.

## Felület és UI-könyvtárak
A felület Vue 3 komponensekből, saját reszponzív CSS-ből és beágyazott SVG-grafikából (ikonok, pontszámsáv, trenddiagram) áll. Új UI-, ikon- vagy CSS-könyvtár nem került a projektbe; a függőségek nem változtak.

A v3.1 felületfrissítés fő elemei:

- **Kezdőlap** (`/`): a két feladat választása, a legutóbbi mentett elemzések és a folyamat rövid leírása.
- **Vezetett, háromlépéses elemzés** kattintható lépésjelzővel, húzd-és-ejtsd fájlfeltöltéssel, automatikus adatellenőrzéssel és a képernyő alján rögzített műveletsávval.
- **Eredménynézet**: összesítő mutatók; csődkockázatnál pontszámsáv, amely minden rekordot a döntési küszöbhöz viszonyítva mutat; a táblázatban pontszámsáv, rendezhető oszlopok, kereső és jelzésszűrő. A rekord részletei (ítélet, küszöbmérő, pótolt értékek, hozzájárulások irányított sávdiagramja) oldalsó panelben nyílnak meg.
- **Mentett elemzés külön oldalon** (`/history/:id`): Eredmények, Utólagos visszamérés (lépésenkénti útmutatóval) és Adatminőség és környezet fül; a jelentés nyomtatása/PDF változatlan.
- **Elemzések és vállalatok**: mentett elemzések szűrése feladat és modell szerint, a vállalati előzménykeresés külön fülön (közvetlen hivatkozással: `/history?company=…`).
- **Modellek és mérések**: összevető táblázat a betöltött modellekről és a benchmarkról, metrikasávokkal.
- Értesítés (toast) a mentésről és a visszamérésről, API-állapot az oldalsávban, mobilnézet, billentyűzetes tartalomugrás, látható fókusz, csökkentett mozgás támogatása.

Az ellenőrzés → becslés → opcionális mentés sorrend, a lenyomat (fingerprint) továbbítása, az oszlop-hozzárendelés, a modell-összehasonlítás és a visszamérés megmaradt. Az API-végpontok és az adatszerződések nem változtak, a Python-projektet a frissítés nem érinti.

## Frontend kódszerkezet
- `src/pages/`: útvonalankénti oldalak – `HomePage`, `RiskPage`, `CostPage` (mindkettő az `AnalysisWorkspace`-t használja), `HistoryPage`, `AnalysisPage` (egy mentett elemzés), `ModelsPage`.
- `src/components/`:
  - `AnalysisWorkspace` – a háromlépéses elemzési folyamat; részei: `ModelPicker` (modellválasztó kártyák), `FileDrop` (húzd-és-ejtsd feltöltés), `ColumnMapping` (oszlop-hozzárendelés), `ValidationReport` (ellenőrzési jelentés szűrhető jelzésekkel), `ScoreStrip` (pontszámok a küszöbhöz viszonyítva), `ExecutiveSummary`, `RowDrawer` (rekordrészletek oldalpanelben), `ComparisonPanel` (többmodelles összehasonlítás).
  - `IndicatorDictionary`, `StatementCalculator`, `CompanyTrends`, `AnalysisReport` (nyomtatható jelentés), `DataTable` (közös táblázatkeret), `AppNavigation`, `ui/AppIcon` (beágyazott SVG-ikonok).
- `src/composables/useAnalysis.ts`: lépésállapot, fájlkiválasztás, automatikus ellenőrzés, oszlop-hozzárendelés, becslés, összehasonlítás, mentés, eredményszűrés és -rendezés.
- `src/composables/useSavedAnalyses.ts`: `useSavedAnalyses` (mentett lista, vállalati előzmények) és `useSavedAnalysis` (egy mentett elemzés: exportok, tényadat-sablon, visszamérés).
- `src/composables/useModelCatalog.ts`, `useIndicatorDictionary.ts`, `useNavigationLock.ts`, `useToast.ts` (rövid visszajelzések).
- `src/utils/format.ts`, `csv.ts`, `exports.ts`: magyar megnevezések, szám- és dátumformázás, CSV-kódolás, fájlletöltés és eredményexport.
- `src/api.ts`: közös JSON API-kliens és hibaszöveg-kezelés; `src/types.ts`: TypeScript-típusok.

## Routing
Az oldalak URL-jét a **Vue Router 4** kezeli (`vue-router` függőség), HTML5 history móddal. Az útvonalak a `src/router/index.ts` fájlban vannak.

| Útvonal | Oldal |
| --- | --- |
| `/` | Kezdőlap |
| `/risk` | Csődkockázat |
| `/cost` | Költségarány |
| `/history` | Elemzések és vállalatok (`?company=` paraméterrel a vállalati előzmények) |
| `/history/:id` | Egy mentett elemzés |
| `/models` | Modellek és mérések |

Az ismeretlen útvonalak a kezdőlapra irányítanak. Az `App.vue` közös alkalmazáskeret, benne `RouterView` jeleníti meg az aktuális oldalt. A kockázati és költségoldal külön elemzési állapottal használja az `AnalysisWorkspace` komponenst. Folyamatban lévő elemzési kérés alatt a navigációt a közös `useNavigationLock` állapot és a router guard tiltja.

Nézetváltáskor az átmeneti fájl, hozzárendelés, ellenőrzés és eredmény törlődik; a mentett elemzések az API-n maradnak. Az URL nem tárol feltöltött fájlt vagy nem mentett eredményt.

Production kiszolgáláskor a webszervernek a frontend útvonalainál az `index.html` fájlt kell visszaadnia (SPA fallback); az `/api` kérések továbbra is a Python API-hoz tartoznak.
