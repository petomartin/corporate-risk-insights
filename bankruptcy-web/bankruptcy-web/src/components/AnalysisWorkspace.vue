<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import StatementCalculator from './StatementCalculator.vue'
import ExecutiveSummary from './ExecutiveSummary.vue'
import DataTable from './DataTable.vue'
import IndicatorDictionary from './IndicatorDictionary.vue'
import ValidationReport from './ValidationReport.vue'
import FileDrop from './FileDrop.vue'
import ModelPicker from './ModelPicker.vue'
import ColumnMapping from './ColumnMapping.vue'
import ScoreStrip from './ScoreStrip.vue'
import RowDrawer from './RowDrawer.vue'
import ComparisonPanel from './ComparisonPanel.vue'
import AppIcon from './ui/AppIcon.vue'
import { useAnalysis, type SortKey } from '../composables/useAnalysis'
import { format } from '../utils/format'

const props = defineProps<{ task: 'risk' | 'cost' }>()
const a = useAnalysis(props.task)
const {
  view, selectedModel, file, pending, pendingLabel, connecting, connectionError, error, result, query, flaggedOnly, page, sortKey, sortDesc,
  selectedRow, available, model, filtered, pages, visible, flagged, incomplete, report, rawColumns, mapping, mappingDirty,
  savedId, comparisons, compareModels, mappingTargets, comparisonRows, step, reachable,
} = a
const router = useRouter()
const risk = computed(() => view.value === 'risk')
const featureCount = computed(() => risk.value ? (model.value?.columns.length ?? 0) : 4)
const steps = [
  { n: 1, title: 'Adatok', sub: 'Modell és CSV-fájl' },
  { n: 2, title: 'Ellenőrzés', sub: 'Formátum és oszlopok' },
  { n: 3, title: 'Eredmények', sub: 'Becslés, mentés, export' },
] as const
const nextHint = computed(() => !file.value ? 'Válassz vagy húzz ide egy CSV-fájlt.'
  : pending.value ? pendingLabel.value
  : mappingDirty.value ? 'A hozzárendelés módosult. Ellenőrizd újra az adatokat.'
  : !report.value ? 'Az ellenőrzés nem futott le.'
  : !report.value.ok ? 'Javítsd a hibákat, majd ellenőrizd újra.'
  : 'Az ellenőrzés sikeres, a becslés indítható.')
const sortLabel = (key: SortKey) => sortKey.value === key ? (sortDesc.value ? 'csökkenő' : 'növekvő') : undefined
const ariaSort = (key: SortKey) => sortKey.value === key ? (sortDesc.value ? 'descending' : 'ascending') : 'none'
</script>

<template>
  <p class="lead" v-if="risk">Pénzügyi mutatók alapján a választott modell kockázati pontszámot ad, és a validációs küszöb felett jelzést. Három lépésben haladunk.</p>
  <p class="lead" v-else>A Ridge modell a következő üzleti év költség / árbevétel arányát becsli; mellette az előző évi arány továbbvitele szolgál referenciaként.</p>

  <ol class="stepper" aria-label="Az elemzés lépései">
    <li v-for="item in steps" :key="item.n" :class="{ current: step === item.n, done: reachable > item.n || (item.n === 3 && !!result) }">
      <button :disabled="item.n > reachable || pending" :aria-current="step === item.n ? 'step' : undefined" @click="a.goTo(item.n)">
        <span class="step-dot" aria-hidden="true"><AppIcon v-if="reachable > item.n || (item.n === 3 && result && step !== 3)" name="check" :size="15" /><template v-else>{{ item.n }}</template></span>
        <span>{{ item.title }}<small>{{ item.sub }}</small></span>
      </button>
    </li>
  </ol>

  <div v-if="pending && pendingLabel" class="progress" role="status"><span class="spinner" aria-hidden="true"></span>{{ pendingLabel }}</div>
  <p v-if="error" class="notice error" role="alert"><AppIcon name="alert" /><span>{{ error }}</span></p>

  <section v-show="step === 1" class="step-panel" :aria-busy="pending">
    <p v-if="connectionError && !available.length" class="hint">A modellek az API elérése után jelennek meg.</p>
    <p v-else-if="!available.length && !connecting" class="notice"><AppIcon name="info" /><span>Ehhez a feladathoz még nincs mentett modell. Futtasd a modell-előkészítést (scripts/13_train_web_models.py), majd indítsd újra az API-t.</span></p>
    <div v-else class="data-step">
      <div class="data-main">
        <ModelPicker v-model="selectedModel" :models="available" :disabled="pending" />
        <template v-if="model">
          <p v-if="!risk" class="notice compact"><AppIcon name="info" /><span>A legutóbbi beszámoló benyújtási napja legyen {{ model.cutoff }} után; a modell eddig nyilvánossá vált célértékeken tanult.</span></p>
          <FileDrop :file="file" :disabled="pending" @select="a.acceptFile" />
          <div class="button-row">
            <a class="button" :href="'/api/template?model=' + encodeURIComponent(model.id)" download="sablon.csv"><AppIcon name="download" />Üres CSV-sablon</a>
            <a class="button" :href="'/api/example?model=' + encodeURIComponent(model.id)" download="pelda.csv"><AppIcon name="download" />{{ risk ? 'Példa a teszthalmazból' : 'Szemléltető példa' }}</a>
            <button v-if="file" class="primary push" :disabled="pending" @click="a.goTo(2)">Tovább az ellenőrzéshez<AppIcon name="next" /></button>
          </div>
        </template>
      </div>
      <aside v-if="model" class="data-help">
        <h2>Segítség az adatokhoz</h2>
        <details class="help-item" open>
          <summary><AppIcon name="info" />Milyen fájlt várunk?</summary>
          <p v-if="risk">Egy sor egy vállalati megfigyelés. Az oszlopok jelentése és mértékegysége feleljen meg a választott benchmarknak. A <code>company_id</code> szabad szöveges azonosító, az <code>observation_date</code> (ÉÉÉÉ-HH-NN) opcionális. Az üres cella és a <code>?</code> hiányzó értéket jelent, ezt a tanításkor rögzített medián pótolja.</p>
          <p v-else>Egy sor egy vállalat egy üzleti éve. Kötelező: <code>company_id</code>, <code>fiscal_year</code>, <code>filed</code> (ÉÉÉÉ-HH-NN), <code>sales</code> és <code>cost</code> (USD). Vállalatonként lehetőleg két egymást követő évet adj meg. A modell amerikai lakásfelújítási és lakberendezési kiskereskedelmi mintán tanult.</p>
          <p>UTF-8 CSV, vessző, pontosvessző vagy tabulátor tagolással; pontosvesszős fájlban tizedesvessző is használható. Legfeljebb 1000 sor, 2 MB.</p>
          <details class="nested"><summary>A modell által várt {{ model.columns.length }} oszlop</summary><p class="column-list">{{ model.columns.join(', ') }}</p></details>
        </details>
      </aside>
    </div>
    <div v-if="model" class="tools">
      <IndicatorDictionary :model="model.id" />
      <StatementCalculator v-if="model.dataset === 'polish_1y'" :disabled="pending" @prepared="a.acceptFile" />
    </div>
  </section>

  <section v-if="step === 2" class="step-panel" :aria-busy="pending">
    <div class="file-summary">
      <AppIcon name="file" :size="22" />
      <div><strong>{{ file?.name }}</strong><small>{{ model ? model.id : '' }}</small></div>
      <button class="push" :disabled="pending" @click="a.goTo(1)"><AppIcon name="back" />Másik fájl vagy modell</button>
    </div>
    <ColumnMapping v-if="rawColumns.length" :columns="rawColumns" :targets="mappingTargets" :mapping="mapping" :disabled="pending" :open="mappingDirty"
      @remap="a.remap" @reset="a.resetMapping" />
    <ValidationReport v-if="report" :key="report.fingerprint ?? 'r'" :report="report" />
    <div class="action-bar">
      <p class="hint" aria-live="polite">{{ nextHint }}</p>
      <button :class="{ primary: mappingDirty || !report }" :disabled="!file || pending" @click="a.validateFile"><AppIcon name="refresh" />Ellenőrzés újra</button>
      <button class="primary" :disabled="!report?.ok || pending || mappingDirty" @click="a.evaluate">{{ risk ? 'Becslés indítása' : 'Előrejelzés indítása' }}<AppIcon name="next" /></button>
    </div>
  </section>

  <section v-if="step === 3 && result" class="step-panel results">
    <div class="results-head">
      <div class="kpis">
        <div><span>Kiértékelt rekord</span><strong>{{ result.rows.length }}</strong></div>
        <div v-if="risk" class="kpi-flag"><span>Kockázati jelzés</span><strong>{{ flagged }}</strong></div>
        <div v-if="risk"><span>Döntési küszöb</span><strong>{{ format(result.threshold, 3) }}</strong></div>
        <div><span>Pótolt bemenetű rekord</span><strong>{{ incomplete }}</strong></div>
      </div>
      <div class="button-row">
        <button :disabled="pending" @click="a.goTo(2)"><AppIcon name="back" />Vissza</button>
        <button @click="a.exportResults"><AppIcon name="download" />Eredmények CSV</button>
        <button class="primary" :disabled="pending || !!savedId" @click="a.saveAnalysis"><AppIcon :name="savedId ? 'check' : 'save'" />{{ savedId ? 'Elemzés elmentve' : 'Elemzés mentése' }}</button>
      </div>
    </div>
    <p v-if="savedId" class="notice ok compact" role="status"><AppIcon name="check" /><span>Elmentve. A jelentést és a visszamérést a mentett elemzés oldalán éred el.</span>
      <button class="link-button" :disabled="pending" @click="router.push({ name: 'analysis', params: { id: savedId } })">Megnyitás</button></p>

    <ScoreStrip v-if="risk && result.threshold != null" :rows="result.rows" :threshold="result.threshold" :selected="selectedRow?.row" @pick="selectedRow = $event" />
    <ExecutiveSummary :result="result" :feature-count="featureCount" :comparisons="comparisons" :expected-models="compareModels.length" />

    <section class="panel">
      <div class="panel-head">
        <div><h2>Rekordszintű eredmények</h2>
          <p class="hint" v-if="risk">A nagyobb pontszám erősebb csődjelzés. Kalibráció nélkül nem közvetlen csődvalószínűség. Kattints egy sorra a magyarázatért.</p>
          <p class="hint" v-else>Költség / árbevétel arány. A Ridge becslés mellett az előző évi arány továbbvitele (referencia) látható.</p></div>
      </div>
      <div class="filters">
        <label class="search"><AppIcon name="search" /><span class="sr-only">Keresés</span><input v-model="query" type="search" placeholder="Vállalat vagy rekordsorszám"></label>
        <div v-if="risk" class="segmented" role="group" aria-label="Szűrés jelzés szerint">
          <button :aria-pressed="!flaggedOnly" @click="flaggedOnly = false">Mind ({{ result.rows.length }})</button>
          <button :aria-pressed="flaggedOnly" @click="flaggedOnly = true">Csak jelzettek ({{ flagged }})</button>
        </div>
      </div>
      <DataTable class="results-table">
        <thead><tr>
          <th :aria-sort="ariaSort('company')"><button class="sort" @click="a.sortBy('company')">Vállalat<AppIcon name="sort" :size="14" /><span class="sr-only">{{ sortLabel('company') }}</span></button></th>
          <template v-if="risk">
            <th :aria-sort="ariaSort('score')"><button class="sort" @click="a.sortBy('score')">Pontszám<AppIcon name="sort" :size="14" /></button></th>
            <th>Jelzés</th>
          </template>
          <template v-else>
            <th>Célév</th><th>Referencia</th>
            <th :aria-sort="ariaSort('prediction')"><button class="sort" @click="a.sortBy('prediction')">Ridge<AppIcon name="sort" :size="14" /></button></th>
            <th :aria-sort="ariaSort('change')"><button class="sort" @click="a.sortBy('change')">Eltérés (szp.)<AppIcon name="sort" :size="14" /></button></th>
          </template>
          <th :aria-sort="ariaSort('missing')"><button class="sort" @click="a.sortBy('missing')">Pótolt<AppIcon name="sort" :size="14" /></button></th>
          <th><span class="sr-only">Részletek</span></th>
        </tr></thead>
        <tbody><tr v-for="row in visible" :key="row.row" class="clickable" :class="{ selected: selectedRow?.row === row.row }" @click="selectedRow = row">
          <td><strong>{{ row.company_id }}</strong><small>{{ row.row }}. rekord</small></td>
          <template v-if="risk">
            <td><div class="score-cell"><span class="score-bar"><i :class="{ flagged: row.flag }" :style="{ width: `${(row.score ?? 0) * 100}%` }"></i><b :style="{ left: `${(result.threshold ?? 0) * 100}%` }"></b></span><span class="num">{{ format(row.score, 4) }}</span></div></td>
            <td><span :class="['tag', { flagged: row.flag }]">{{ row.flag ? 'Jelzett' : 'Nem jelzett' }}</span></td>
          </template>
          <template v-else>
            <td>{{ row.target_year }}</td>
            <td class="num">{{ format((row.baseline ?? 0) * 100, 2) }}%</td>
            <td class="num">{{ format((row.prediction ?? 0) * 100, 2) }}%</td>
            <td class="num"><span :class="['delta', { up: (row.change_pp ?? 0) > 0, down: (row.change_pp ?? 0) < 0 }]">{{ (row.change_pp ?? 0) > 0 ? '+' : '' }}{{ format(row.change_pp, 2) }}</span></td>
          </template>
          <td><span :class="{ 'text-warn': row.missing > 0 }">{{ row.missing }}</span></td>
          <td class="row-action"><button class="link-button" @click.stop="selectedRow = row">Részletek</button></td>
        </tr></tbody>
      </DataTable>
      <p v-if="!filtered.length" class="empty">Nincs a szűrésnek megfelelő rekord.</p>
      <div v-if="pages > 1" class="pagination">
        <button :disabled="page === 1" @click="page--"><AppIcon name="back" />Előző</button>
        <span>{{ page }} / {{ pages }} oldal · {{ filtered.length }} rekord</span>
        <button :disabled="page === pages" @click="page++">Következő<AppIcon name="next" /></button>
      </div>
    </section>

    <ComparisonPanel v-if="risk && compareModels.length > 1" :comparisons="comparisons" :rows="comparisonRows" :count="compareModels.length"
      :pending="pending" :row-for="a.comparisonRow" @run="a.compare" @export="a.exportComparison" />
    <div class="restart"><button :disabled="pending" @click="a.startOver"><AppIcon name="upload" />Új elemzés másik fájllal</button></div>
  </section>

  <RowDrawer v-if="result" :row="selectedRow" :task="result.task" :threshold="result.threshold" :model="result.model" :created="result.created"
    :feature-count="featureCount" @close="selectedRow = undefined" />
</template>
