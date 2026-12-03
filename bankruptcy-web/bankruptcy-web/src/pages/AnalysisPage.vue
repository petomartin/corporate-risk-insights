<script setup lang="ts">
import { computed, ref, toRef } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import AnalysisReport from '../components/AnalysisReport.vue'
import DataTable from '../components/DataTable.vue'
import FileDrop from '../components/FileDrop.vue'
import RowDrawer from '../components/RowDrawer.vue'
import AppIcon from '../components/ui/AppIcon.vue'
import { metricNames, useSavedAnalysis } from '../composables/useSavedAnalyses'
import { download } from '../utils/csv'
import { dateTime, fmt, modelLabel, taskName } from '../utils/format'
import type { ResultRow } from '../types'

const props = defineProps<{ id: string }>()
const { selected, error, busy, open, template, outcomes, exportSaved, printReport } = useSavedAnalysis(toRef(props, 'id'))
const router = useRouter()
const tab = ref<'results' | 'evaluation' | 'quality'>('results')
const row = ref<ResultRow>()
const risk = computed(() => selected.value?.task === 'risk')
const flagged = computed(() => selected.value?.result.rows.filter(item => item.flag).length ?? 0)
const mappingEntries = computed(() => Object.entries(selected.value?.mapping ?? {}).filter(([from, to]) => from !== to))
const showCompany = (id: string) => router.push({ name: 'history', query: { company: id } })
</script>

<template>
  <RouterLink :to="{ name: 'history' }" class="back-link"><AppIcon name="back" :size="16" />Vissza az elemzésekhez</RouterLink>
  <p v-if="busy && !selected" class="progress" role="status"><span class="spinner" aria-hidden="true"></span>Elemzés betöltése…</p>
  <div v-if="error" class="notice error" role="alert"><AppIcon name="alert" /><span>{{ error }}</span><button v-if="!selected" @click="open">Újra</button></div>

  <template v-if="selected">
    <div class="detail-head">
      <div>
        <h2>{{ modelLabel(selected.model) }}</h2>
        <p class="hint">{{ taskName(selected.task) }} · mentve {{ dateTime(selected.saved_at) }} · modellváltozat {{ selected.model_created }}</p>
      </div>
      <div class="button-row">
        <button @click="exportSaved"><AppIcon name="download" />Eredmény CSV</button>
        <button @click="download(selected.input_csv, 'eredeti_bemenet.csv')"><AppIcon name="file" />Eredeti bemenet</button>
        <button class="primary" @click="printReport"><AppIcon name="print" />Jelentés / PDF</button>
      </div>
    </div>
    <div class="kpis">
      <div><span>Eredményrekord</span><strong>{{ selected.result.rows.length }}</strong></div>
      <div v-if="risk" class="kpi-flag"><span>Kockázati jelzés</span><strong>{{ flagged }}</strong></div>
      <div v-if="risk"><span>Döntési küszöb</span><strong>{{ fmt(selected.result.threshold, 3) }}</strong></div>
      <div><span>Adatminőségi figyelmeztetés</span><strong>{{ selected.validation.warning_count }}</strong></div>
      <div><span>Visszamérés</span><strong class="small">{{ selected.evaluation ? `${selected.evaluation.matched} / ${selected.evaluation.total}` : 'Még nincs' }}</strong></div>
    </div>

    <div class="tabs" role="tablist" aria-label="Elemzés részei">
      <button role="tab" :aria-selected="tab === 'results'" @click="tab = 'results'"><AppIcon name="table" />Eredmények</button>
      <button role="tab" :aria-selected="tab === 'evaluation'" @click="tab = 'evaluation'"><AppIcon name="check" />Utólagos visszamérés</button>
      <button role="tab" :aria-selected="tab === 'quality'" @click="tab = 'quality'"><AppIcon name="info" />Adatminőség és környezet</button>
    </div>

    <section v-if="tab === 'results'" class="panel" role="tabpanel">
      <p class="hint">Kattints egy sorra a részletekért. A vállalati azonosítóra kattintva {{ selected.identified ? 'megnyílnak az előzmények' : 'nincs előzmény: ebben az elemzésben nem volt company_id' }}.</p>
      <DataTable class="results-table saved-table"><thead><tr><th>Rekord</th><th>Vállalat</th><th>Megfigyelés</th><th>Eredmény</th><th>Pótolt</th></tr></thead><tbody>
        <tr v-for="item in selected.result.rows" :key="item.row" class="clickable" @click="row = item">
          <td>{{ item.row }}</td>
          <td><button class="link-button" :disabled="busy || !selected.identified" @click.stop="showCompany(item.company_id)">{{ item.company_id }}</button></td>
          <td>{{ item.observation_date ?? 'Nincs megadva' }}</td>
          <td v-if="risk"><span :class="['tag', { flagged: item.flag }]">{{ item.flag ? 'Jelzett' : 'Nem jelzett' }}</span> <span class="num">{{ fmt(item.score, 4) }}</span></td>
          <td v-else>{{ item.target_year }}: <span class="num">{{ fmt((item.prediction ?? 0) * 100) }}%</span> <small>referencia {{ fmt((item.baseline ?? 0) * 100) }}%</small></td>
          <td>{{ item.missing }}</td>
        </tr></tbody></DataTable>
    </section>

    <section v-else-if="tab === 'evaluation'" class="panel" role="tabpanel">
      <ol class="how-to">
        <li><div><strong>Töltsd le a tényadat-sablont.</strong>
          <p class="hint" v-if="risk">Oszlopok: <code>row</code>, <code>actual_class</code> (0 = nem csődös, 1 = csődös). A tényadat a modell céljával egyező előrejelzési időszakra vonatkozzon.</p>
          <p class="hint" v-else>Oszlopok: <code>row</code>, <code>target_year</code>, <code>actual_ratio</code> (költség / árbevétel arány, például 0.65). A célév egyezzen a becsléssel.</p>
          <button :disabled="busy" @click="template"><AppIcon name="download" />Tényadat-sablon</button></div></li>
        <li><div><strong>Töltsd ki a később megismert tényadatokkal.</strong><p class="hint">A row a mentett eredmény rekordsorszáma. A még ismeretlen kimenetű sorokat töröld.</p></div></li>
        <li><div><strong>Töltsd fel a kitöltött fájlt.</strong><p class="hint">A rendszer a mentett becsléseket méri vissza, a modellt nem tanítja újra.</p>
          <p v-if="selected.evaluation" class="notice compact"><AppIcon name="info" /><span>Az új fájl felülírja a korábbi visszamérést; add meg benne az összes jelenleg ismert tényadatot.</span></p>
          <FileDrop :disabled="busy" label="Húzd ide a kitöltött tényadatfájlt, vagy kattints a tallózáshoz" @select="outcomes" /></div></li>
      </ol>
      <template v-if="selected.evaluation">
        <h3>Eredmény · {{ selected.evaluation.matched }} / {{ selected.evaluation.total }} rekord visszamérve</h3>
        <p class="hint">{{ dateTime(selected.evaluation.evaluated_at) }}<template v-if="risk"> · Egyetlen valós osztály esetén az AP és a ROC AUC üres.</template></p>
        <dl class="metric-grid"><div v-for="(value, key) in selected.evaluation.metrics" :key="key"><dt>{{ metricNames[key] ?? key }}</dt><dd>{{ fmt(value, 4) }}</dd></div></dl>
      </template>
    </section>

    <section v-else class="panel" role="tabpanel">
      <dl class="mini-stats">
        <div><dt>Adatsor</dt><dd>{{ selected.validation.rows }}</dd></div>
        <div :class="{ warn: selected.validation.warning_count }"><dt>Figyelmeztetés</dt><dd>{{ selected.validation.warning_count }}</dd></div>
        <div><dt>Hiányzó számérték</dt><dd>{{ selected.validation.missing_cells }}</dd></div>
        <div><dt>Tartományon kívüli</dt><dd>{{ selected.validation.outside_cells }}</dd></div>
      </dl>
      <h3>Oszlop-hozzárendelés</h3>
      <p v-if="!mappingEntries.length" class="hint">Nem volt átnevezett vagy kihagyott oszlop.</p>
      <DataTable v-else><thead><tr><th>Fájl oszlopa</th><th>Modell bemenete</th></tr></thead><tbody><tr v-for="[from, to] in mappingEntries" :key="from"><td>{{ from }}</td><td>{{ to === '__ignore__' ? 'Kihagyva' : to }}</td></tr></tbody></DataTable>
      <h3>Csomagverziók</h3>
      <dl class="metric-grid"><div v-for="(value, key) in selected.versions" :key="key"><dt>{{ key }}</dt><dd>{{ value }}</dd></div></dl>
      <p class="hint">Elemzésazonosító: {{ selected.id }}</p>
    </section>

    <RowDrawer :row="row" :task="selected.task" :threshold="selected.result.threshold" :model="selected.model" :created="selected.model_created" @close="row = undefined" />
    <AnalysisReport :analysis="selected" />
  </template>
</template>
