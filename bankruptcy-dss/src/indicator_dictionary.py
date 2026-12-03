"""Human-readable input dictionary. UCI definitions translated to Hungarian.

Sources licensed CC BY 4.0:
Tomczak (2016), Polish Companies Bankruptcy, doi:10.24432/C5F600.
Taiwanese Bankruptcy Prediction (2020), doi:10.24432/C5004D.
Translations and uncertainty annotations are project additions.
"""
import io
import pandas as pd

POLISH_SOURCE = "https://archive.ics.uci.edu/dataset/365/polish+companies+bankruptcy+data"
TAIWAN_SOURCE = "https://archive.ics.uci.edu/dataset/572/taiwanese+bankruptcy+prediction"
# Index corresponds to Attr1...Attr64. Units describe the published expression.
POLISH = """Nettó eredmény eszközarányosan|nettó eredmény / összes eszköz|arány
Kötelezettségek eszközarányosan|összes kötelezettség / összes eszköz|arány
Nettó forgótőke eszközarányosan|nettó forgótőke / összes eszköz|arány
Likviditási ráta|forgóeszközök / rövid lejáratú kötelezettségek|arány
Likvid tartalék működési kiadásokhoz|(pénzeszközök + rövid lejáratú értékpapírok + követelések − rövid lejáratú kötelezettségek) / (működési ráfordítások − értékcsökkenés) × 365|nap
Felhalmozott eredmény eszközarányosan|felhalmozott eredmény / összes eszköz|arány
EBIT eszközarányosan|EBIT / összes eszköz|arány
Saját tőke könyv szerinti értéke kötelezettségarányosan|saját tőke könyv szerinti értéke / összes kötelezettség|arány
Értékesítés eszközarányosan|értékesítés / összes eszköz|fordulat
Saját tőke eszközaránya|saját tőke / összes eszköz|arány
Korrigált eredmény eszközarányosan|(gross profit + rendkívüli tételek + pénzügyi ráfordítások) / összes eszköz|arány
Eredmény rövid kötelezettséghez|gross profit / rövid lejáratú kötelezettségek|arány
Eredmény és amortizáció értékesítésarányosan|(gross profit + értékcsökkenés) / értékesítés|arány
Eredmény és kamat eszközarányosan|(gross profit + kamat) / összes eszköz|arány
Kötelezettségek eredményfedezeti időtartama|összes kötelezettség × 365 / (gross profit + értékcsökkenés)|nap
Eredmény és amortizáció kötelezettségarányosan|(gross profit + értékcsökkenés) / összes kötelezettség|arány
Eszközök kötelezettségaránya|összes eszköz / összes kötelezettség|arány
Eredmény eszközarányosan|gross profit / összes eszköz|arány
Eredmény értékesítésarányosan|gross profit / értékesítés|arány
Készlettartási idő értékesítéssel számítva|készletek × 365 / értékesítés|nap
Értékesítés éves hányadosa|értékesítés az aktuális évben / értékesítés az előző évben|arány
Működési eredmény eszközarányosan|működési eredmény / összes eszköz|arány
Nettó eredmény értékesítésarányosan|nettó eredmény / értékesítés|arány
Hároméves eredmény eszközarányosan|gross profit (3 év) / összes eszköz|arány
Jegyzett tőkén felüli saját tőke eszközaránya|(saját tőke − jegyzett tőke) / összes eszköz|arány
Nettó eredmény és amortizáció kötelezettségaránya|(nettó eredmény + értékcsökkenés) / összes kötelezettség|arány
Működési eredmény pénzügyi ráfordításokhoz|működési eredmény / pénzügyi ráfordítások|arány
Nettó forgótőke befektetett eszközökhöz|nettó forgótőke / befektetett eszközök|arány
Eszközállomány logaritmusa|az összes eszköz logaritmusa|forrás szerinti logaritmikus skála
Pénzeszközökkel csökkentett kötelezettség értékesítésaránya|(összes kötelezettség − pénzeszközök) / értékesítés|arány
Eredmény és kamat értékesítésarányosan|(gross profit + kamat) / értékesítés|arány
Folyó kötelezettségek költségfedezeti ideje|folyó kötelezettségek × 365 / értékesített termékek költsége|nap
Működési ráfordítások rövid kötelezettségekhez|működési ráfordítások / rövid lejáratú kötelezettségek|arány
Működési ráfordítások összes kötelezettséghez|működési ráfordítások / összes kötelezettség|arány
Értékesítési eredmény eszközarányosan|értékesítési eredmény / összes eszköz|arány
Teljes értékesítés eszközaránya|teljes értékesítés / összes eszköz|fordulat
Gyorsan mobilizálható eszközök hosszú kötelezettségekhez|(forgóeszközök − készletek) / hosszú lejáratú kötelezettségek|arány
Tartós tőke eszközaránya|tartós tőke / összes eszköz|arány
Értékesítési eredményhányad|értékesítési eredmény / értékesítés|arány
Pénzjellegű eszközök rövid kötelezettségekhez|(forgóeszközök − készletek − követelések) / rövid lejáratú kötelezettségek|arány
Kötelezettségek korrigált működési eredményhez|összes kötelezettség / ((működési eredmény + értékcsökkenés) × (12/365))|forrás szerinti skála
Működési eredményhányad|működési eredmény / értékesítés|arány
Követelés- és készletforgási idő együtt|követelésforgási idő + készletforgási idő napokban|nap
Követelések beszedési ideje|követelések × 365 / értékesítés|nap
Nettó eredmény készletarányosan|nettó eredmény / készletek|arány
Likviditási gyorsráta|(forgóeszközök − készletek) / rövid lejáratú kötelezettségek|arány
Készlettartási idő költséggel számítva|készletek × 365 / értékesített termékek költsége|nap
Forrás szerinti EBITDA eszközarányosan|(működési eredmény − értékcsökkenés) / összes eszköz|arány
Forrás szerinti EBITDA értékesítésarányosan|(működési eredmény − értékcsökkenés) / értékesítés|arány
Forgóeszközök kötelezettségaránya|forgóeszközök / összes kötelezettség|arány
Rövid kötelezettségek eszközaránya|rövid lejáratú kötelezettségek / összes eszköz|arány
Rövid kötelezettségek költségfedezeti ideje|rövid lejáratú kötelezettségek × 365 / értékesített termékek költsége|nap
Saját tőke befektetett eszközökhöz|saját tőke / befektetett eszközök|arány
Tartós tőke befektetett eszközökhöz|tartós tőke / befektetett eszközök|arány
Nettó forgótőke összege|nettó forgótőke|forrás szerinti pénzösszeg
Értékesítési költséggel csökkentett bevételhányad|(értékesítés − értékesített termékek költsége) / értékesítés|arány
Korrigált likviditási mutató|(forgóeszközök − készletek − rövid lejáratú kötelezettségek) / (értékesítés − gross profit − értékcsökkenés)|arány
Összköltség értékesítésarányosan|összes költség / teljes értékesítés|arány
Hosszú kötelezettségek saját tőkéhez|hosszú lejáratú kötelezettségek / saját tőke|arány
Készletek forgási sebessége|értékesítés / készletek|fordulat
Követelések forgási sebessége|értékesítés / követelések|fordulat
Rövid kötelezettségek értékesítési fedezeti ideje|rövid lejáratú kötelezettségek × 365 / értékesítés|nap
Értékesítés rövid kötelezettségekhez|értékesítés / rövid lejáratú kötelezettségek|arány
Befektetett eszközök forgási sebessége|értékesítés / befektetett eszközök|fordulat"""
TAIWAN_NAMES = """ROA(C), forrás szerinti kamat- és amortizációkezeléssel
ROA(A), forrás szerinti adó- és kamatkezeléssel
ROA(B), forrás szerinti adó- és amortizációkezeléssel
Működési bruttó eredményhányad
Realizált értékesítési bruttó eredményhányad
Működési eredményráta
Adózás előtti nettó eredményráta
Adózás utáni nettó eredményráta
Alaptevékenységen kívüli eredmény bevételaránya
Folyamatos tevékenység adózott eredményrátája
Működési ráfordítások aránya
Kutatás-fejlesztési ráfordítások aránya
Cash flow ráta
Kamatozó adósság kamatrátája
Adóráta (A)
Egy részvényre jutó nettó érték (B)
Egy részvényre jutó nettó érték (A)
Egy részvényre jutó nettó érték (C)
Négy negyedév tartós részvényenkénti eredménye
Egy részvényre jutó cash flow
Egy részvényre jutó bevétel
Egy részvényre jutó működési eredmény
Egy részvényre jutó adózás előtti nettó eredmény
Realizált bruttó értékesítési eredmény növekedése
Működési eredmény növekedése
Adózott nettó eredmény növekedése
Szokásos nettó eredmény növekedése
Folyamatos nettó eredmény növekedése
Eszközállomány növekedése
Nettó érték növekedése
Eszközarányos megtérülés növekedési mutatója
Pénz-visszaforgatási arány
Likviditási ráta
Likviditási gyorsráta
Kamatráfordítások aránya
Összes adósság nettó vagyonhoz
Adósságráta
Nettó vagyon eszközaránya
Hosszú távú finanszírozás megfelelősége (A)
Hitelre utaltság
Függő kötelezettségek nettó vagyonhoz
Működési eredmény befizetett tőkéhez
Adózás előtti nettó eredmény befizetett tőkéhez
Készletek és követelések nettó értékhez
Összes eszköz forgási sebessége
Követelések forgási sebessége
Átlagos követelésbeszedési idő
Készletek forgási sebessége
Befektetett eszközök forgási sebessége
Nettó vagyon forgási sebessége
Egy főre jutó bevétel
Egy főre jutó működési eredmény
Egy főre jutó allokációs ráta
Nettó forgótőke eszközarányosan
Gyorsan mobilizálható eszközök eszközaránya
Forgóeszközök eszközaránya
Pénzeszközök eszközaránya
Gyorsan mobilizálható eszközök rövid kötelezettségekhez
Pénzeszközök rövid kötelezettségekhez
Rövid kötelezettségek eszközaránya
Működési források kötelezettségekhez
Készletek nettó forgótőkéhez
Készletek rövid kötelezettségekhez
Rövid kötelezettségek összes kötelezettséghez
Nettó forgótőke saját tőkéhez
Rövid kötelezettségek saját tőkéhez
Hosszú kötelezettségek forgóeszközökhöz
Felhalmozott eredmény eszközarányosan
Összes bevétel összes ráfordításhoz
Összes ráfordítás eszközarányosan
Forgóeszközök forgási sebessége
Gyorsan mobilizálható eszközök forgási sebessége
Nettó forgótőke forgási sebessége
Pénzeszközök forgási sebessége
Cash flow értékesítésarányosan
Befektetett eszközök eszközaránya
Rövid kötelezettségek kötelezettségaránya
Rövid kötelezettségek saját tőkéhez
Saját tőke hosszú kötelezettségekhez
Cash flow eszközarányosan
Cash flow kötelezettségarányosan
Működési cash flow eszközarányosan
Cash flow saját tőkéhez
Rövid kötelezettségek forgóeszközökhöz
Kötelezettségek meghaladják az eszközöket
Nettó eredmény eszközarányosan
Eszközállomány GNP-árhoz viszonyítva
Hitel nélküli működés időtartama
Bruttó eredmény értékesítésaránya
Nettó eredmény részvényesi tőkéhez
Kötelezettségek saját tőkéhez
Pénzügyi tőkeáttétel foka
Kamatfedezeti mutató, forrás szerinti definíció
Nettó eredmény jelzőváltozó
Saját tőke kötelezettségaránya""".splitlines()

TAIWAN_KEYS = ['ROA(C) before interest and depreciation before interest', 'ROA(A) before interest and % after tax', 'ROA(B) before interest and depreciation after tax', 'Operating Gross Margin', 'Realized Sales Gross Margin', 'Operating Profit Rate', 'Pre-tax net Interest Rate', 'After-tax net Interest Rate', 'Non-industry income and expenditure/revenue', 'Continuous interest rate (after tax)', 'Operating Expense Rate', 'Research and development expense rate', 'Cash flow rate', 'Interest-bearing debt interest rate', 'Tax rate (A)', 'Net Value Per Share (B)', 'Net Value Per Share (A)', 'Net Value Per Share (C)', 'Persistent EPS in the Last Four Seasons', 'Cash Flow Per Share', 'Revenue Per Share (Yuan ¥)', 'Operating Profit Per Share (Yuan ¥)', 'Per Share Net profit before tax (Yuan ¥)', 'Realized Sales Gross Profit Growth Rate', 'Operating Profit Growth Rate', 'After-tax Net Profit Growth Rate', 'Regular Net Profit Growth Rate', 'Continuous Net Profit Growth Rate', 'Total Asset Growth Rate', 'Net Value Growth Rate', 'Total Asset Return Growth Rate Ratio', 'Cash Reinvestment %', 'Current Ratio', 'Quick Ratio', 'Interest Expense Ratio', 'Total debt/Total net worth', 'Debt ratio %', 'Net worth/Assets', 'Long-term fund suitability ratio (A)', 'Borrowing dependency', 'Contingent liabilities/Net worth', 'Operating profit/Paid-in capital', 'Net profit before tax/Paid-in capital', 'Inventory and accounts receivable/Net value', 'Total Asset Turnover', 'Accounts Receivable Turnover', 'Average Collection Days', 'Inventory Turnover Rate (times)', 'Fixed Assets Turnover Frequency', 'Net Worth Turnover Rate (times)', 'Revenue per person', 'Operating profit per person', 'Allocation rate per person', 'Working Capital to Total Assets', 'Quick Assets/Total Assets', 'Current Assets/Total Assets', 'Cash/Total Assets', 'Quick Assets/Current Liability', 'Cash/Current Liability', 'Current Liability to Assets', 'Operating Funds to Liability', 'Inventory/Working Capital', 'Inventory/Current Liability', 'Current Liabilities/Liability', 'Working Capital/Equity', 'Current Liabilities/Equity', 'Long-term Liability to Current Assets', 'Retained Earnings to Total Assets', 'Total income/Total expense', 'Total expense/Assets', 'Current Asset Turnover Rate', 'Quick Asset Turnover Rate', 'Working capitcal Turnover Rate', 'Cash Turnover Rate', 'Cash Flow to Sales', 'Fixed Assets to Assets', 'Current Liability to Liability', 'Current Liability to Equity', 'Equity to Long-term Liability', 'Cash Flow to Total Assets', 'Cash Flow to Liability', 'CFO to Assets', 'Cash Flow to Equity', 'Current Liability to Current Assets', 'Liability-Assets Flag', 'Net Income to Total Assets', 'Total assets to GNP price', 'No-credit Interval', 'Gross Profit to Sales', "Net Income to Stockholder's Equity", 'Liability to Equity', 'Degree of Financial Leverage (DFL)', 'Interest Coverage Ratio (Interest expense to EBIT)', 'Net Income Flag', 'Equity to Liability']
TAIWAN_LABELS = dict(zip(TAIWAN_KEYS, TAIWAN_NAMES, strict=True))

COST = {
 "company_id": ("Vállalati azonosító", "Azonos vállalat minden évben azonos jelölést kapjon.", "szöveg", "MINTA-01"),
 "fiscal_year": ("Üzleti év", "Az éves beszámoló üzleti évének azonosítója.", "év", "2025"),
 "filed": ("Beszámoló benyújtása", "Az a nap, amikor az adott beszámoló nyilvánossá vált.", "ÉÉÉÉ-HH-NN", "2026-04-30"),
 "sales": ("Éves nettó árbevétel", "Teljes üzleti év nettó árbevétele, a modellhez USD-ben.", "USD", "1100000"),
 "cost": ("Értékesítés éves költsége", "A nettó árbevételhez tartozó közvetlen értékesítési költség.", "USD", "660000"),
}


def dictionary(bundle):
    entries = []
    examples = pd.read_csv(io.StringIO(bundle["example"]))
    if bundle["task"] == "cost":
        for key in bundle["columns"]:
            label, formula, unit, example = COST[key]
            entries.append({"key": key, "label": label, "formula": formula, "unit": unit,
                            "example": example, "note": "Projektbeli bemeneti definíció.", "source": None})
    else:
        polish = [line.split("|") for line in POLISH.splitlines()]
        for index, key in enumerate(bundle["columns"]):
            available = examples[key].dropna()
            example = str(available.iloc[0]) if len(available) else "A mintában hiányzik"
            if bundle["dataset"] == "polish_1y":
                label, formula, unit = polish[int(key.removeprefix("Attr")) - 1]
                note = "A forrás szerinti értéket add meg. Arány esetén 0,2 jelent 20%-ot."
                if "gross profit" in formula:
                    note += " A gross profit forrásfogalom pontos számviteli megfeleltetése külön ellenőrzést igényel."
                if key in ["Attr24", "Attr29", "Attr38", "Attr54", "Attr55"]:
                    note += " A forrás az aggregálást, logaritmusalapot, pénzegységet vagy fogalmi részletet nem bontja ki teljesen."
                if key in ["Attr48", "Attr49"]:
                    note = "A forrás EBITDA megnevezése mellett kivonás szerepel. Az ellentmondást megőriztük; automatikus beszámoló-konverzióhoz tisztázandó."
                source = POLISH_SOURCE
            else:
                label = TAIWAN_LABELS.get(key, key)
                formula = "Az eredeti mezőnév szerinti mutató. A teljes számítás és bemeneti transzformáció nincs egyértelműen dokumentálva."
                unit = "benchmark bemeneti skálája"
                note = "A magyar név értelmezési segítség. A példaszám a tárolt tesztmintából származik. A nyers beszámolóértéket vagy százalékot közvetlenül ne helyettesítsd be."
                source = TAIWAN_SOURCE
            entries.append({"key": key, "label": label, "formula": formula, "unit": unit,
                            "example": example, "note": note, "source": source})
    return {"entries": entries, "model": bundle["id"]}
