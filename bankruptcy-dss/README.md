# Vállalati csődkockázati benchmark és költségadat-próba

## Futtatás

Az új benchmarkot a projekt gyökerében futtasd. A kísérleti környezet CPython 3.12.14 volt. Az eredeti, 01–05-ös pilot scriptekhez a meglévő adatokat és a korábbi eredményeket is tartalmazza a csomag.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts/06_benchmark.py --models dummy logistic lightgbm ebm
```

Linuxon a virtuális környezet Python-parancsa `.venv/bin/python`. A futási idő mérséklésére érdemes 2–4 BLAS/PyTorch szálat beállítani. A TabPFN opcionális függőségeihez telepíthető a CPU-s PyTorch, majd a második követelménylista.

```powershell
.\.venv\Scripts\python.exe -m pip install torch==2.7.1 --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m pip install -r requirements-tabpfn.txt
$env:OMP_NUM_THREADS = "3"
$env:MKL_NUM_THREADS = "3"
.\.venv\Scripts\python.exe scripts/06_benchmark.py --models dummy logistic lightgbm ebm tabpfn --training-limit 256 --evaluation-limit 256 --tabpfn-batch-size 256 --output results/benchmark_256 --tabpfn-checkpoint models/tabpfn-v2-classifier.ckpt
```

A `tabpfn-v2-classifier.ckpt` a [Prior Labs modelloldaláról](https://huggingface.co/Prior-Labs/TabPFN-v2-clf/blob/main/tabpfn-v2-classifier.ckpt) tölthető le, és a `models/` mappába tehető. A használt checkpoint SHA-256 értéke `f65a35685aeef42e31b796d9bfa34e68d6fc780bc98e7bff7763802964cf435f`. A TabPFN v2 egy modelltaggal és 256 soros becslési kötegekkel fut. A teljes tanítórész CPU-s TabPFN-kísérlete nem fejeződött be. A külön CPU-s pilotban mind az öt modell ugyanazt a stratifikált 256 tanító-, 256 validációs és 256 tesztrekordot használja. Az alminták a teljes benchmark megfelelő részhalmazaiból származnak. A kisebb pozitív esetszám miatt a pilot AP-ja érzékenyebb az egyedi rekordokra. A két futást külön kell értelmezni.

## Protokoll és eredményfájlok

- A tajvani és a lengyel adatok külön benchmarkot alkotnak. A lengyel forrás 5910 sorából 60 egyező bemenetű és egyező címkéjű ismétlést távolít el a kód. Az első előfordulás megmarad. A fájlban szereplő `?` értékek hiányzók. A csomagban az eredeti ARFF szerepel.
- Rögzített 42-es maggal készül 20% stratifikált teszt, majd a fejlesztői rész egynegyede lesz validáció. A tajvani tesztrész rekordjai egyeznek az eredeti pilot tesztjével. A forrásfájlok nem tartalmaznak használható rekorddátumot vagy cégazonosítót, így a teszt adathalmazon belüli általánosítást mér.
- Az imputálás, konstans jellemzők szűrése és a logisztikus regresszió skálázása a tanítórészen illeszkedik. Az EBM belső korai leállítása is a neki átadott tanítórészen belül történik. A logisztikus regresszió és a LightGBM osztálysúlyozást használ. Ezek előre rögzített modellbeállítások.
- A validáció pozitív osztályra számított maximális F1-értéke adja a döntési küszöböt. Egyező F1-nél a magasabb küszöb nyer. A teszt fő metrikája az AP, a küszöböt igénylő metrikák a validációs küszöböt használják. A `score` oszlop rangsorolási pontszám.
- A `dataset.json` bemeneti fájlhash-t és darabszámokat ad. A `split.csv` sorazonosítója a fejléc nélküli, egytől számozott nyers adatsor. Az almintás eredményekben az `unused_` előtag az eredeti részhalmaz adott futásban kimaradó rekordjait jelöli. A `*_metrics.csv` és `*_predictions.csv` validációs és tesztkimeneteket ad. A `*_run.json` a környezetet és a konfigurációt rögzíti. A `comparison.csv` az átadott futások összesített teszteredménye.

## Költségadat-próba

A `results/cost_pilot/` mappában 15 vállalat–év és 12 egymást követő évpár van. A `cost_panel.csv` USD-ben tartalmazza az összegeket, az eredeti jelentések linkjével és benyújtási dátumával. A `cost_year_pairs.csv` a következő évi célértéket és az előző évi arány egyszerű referenciájának hibáját tartalmazza. A becslési időpont az adott üzleti év mintabeli legkésőbbi 10-K benyújtási napjának vége. Az Excel-munkafüzet külön tartalmazza a lefedettségi táblát és a három kézzel ellenőrzött 2024-es rekordot.

```powershell
.\.venv\Scripts\python.exe scripts/07_cost_pilot.py --cache .sec-cache --user-agent "Saját név sajat.email@example.com"
```

## Források

- *Taiwanese Bankruptcy Prediction* (2020), UCI. [DOI](https://doi.org/10.24432/C5004D)
- Tomczak, S. (2016), *Polish Companies Bankruptcy*, UCI. [DOI](https://doi.org/10.24432/C5F600)
- Mindkét UCI-adathalmaz [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) licencű. A csomag nyers fájljai forrásformátumban szerepelnek.
- *SEC EDGAR Company Facts*. [API és adatforrás](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)
- Hollmann és mtsai, *Accurate predictions on small data with a tabular foundation model*. [DOI](https://doi.org/10.1038/s41586-024-08328-6)
