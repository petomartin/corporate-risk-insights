<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import CompanyTrends from '../components/CompanyTrends.vue'
import DataTable from '../components/DataTable.vue'
import AppIcon from '../components/ui/AppIcon.vue'
import { useSavedAnalyses } from '../composables/useSavedAnalyses'
import { dateTime, fmt, modelLabel, taskName } from '../utils/format'
const { records, error, busy, loaded, query, history, searchedCompany, refresh, company } = useSavedAnalyses()
const route = useRoute(), router = useRouter()
const tab = ref<'analyses' | 'company'>(route.query.company ? 'company' : 'analyses')
const taskFilter = ref<'all' | 'risk' | 'cost'>('all')
const text = ref('')
const shown = computed(() => records.value
  .filter(item => taskFilter.value === 'all' || item.task === taskFilter.value)
  .filter(item => !text.value.trim() || modelLabel(item.model).toLocaleLowerCase().includes(text.value.trim().toLocaleLowerCase()) || item.model.includes(text.value.trim())))
const open = (id: string) => router.push({ name: 'analysis', params: { id } })
function search() { if (query.value.trim()) router.replace({ query: { company: query.value.trim() } }) }
watch(() => route.query.company, value => { if (typeof value === 'string' && value) { tab.value = 'company'; void company(value) } })
onMounted(() => { const value = route.query.company; if (typeof value === 'string' && value) void company(value) })
</script>
<template>
  <p class="lead">A mentett elemzések pillanatképek: újratanítás után is az eredeti eredményt és modellváltozatot mutatják. Vállalati azonosító alapján az előzmények is visszakereshetők.</p>
  <div class="tabs" role="tablist" aria-label="Nézet">
    <button role="tab" :aria-selected="tab === 'analyses'" @click="tab = 'analyses'"><AppIcon name="history" />Mentett elemzések <span class="count">{{ records.length }}</span></button>
    <button role="tab" :aria-selected="tab === 'company'" @click="tab = 'company'"><AppIcon name="building" />Vállalati előzmények</button>
  </div>
  <p v-if="error" class="notice error" role="alert"><AppIcon name="alert" /><span>{{ error }}</span></p>

  <section v-if="tab === 'analyses'" class="panel" role="tabpanel">
    <div class="filters">
      <label class="search"><AppIcon name="search" /><span class="sr-only">Szűrés modellre</span><input v-model="text" type="search" placeholder="Szűrés modellre"></label>
      <div class="segmented" role="group" aria-label="Feladat">
        <button :aria-pressed="taskFilter === 'all'" @click="taskFilter = 'all'">Mind</button>
        <button :aria-pressed="taskFilter === 'risk'" @click="taskFilter = 'risk'">Csődkockázat</button>
        <button :aria-pressed="taskFilter === 'cost'" @click="taskFilter = 'cost'">Költségarány</button>
      </div>
      <button class="push" :disabled="busy" @click="refresh"><AppIcon name="refresh" />Lista frissítése</button>
    </div>
    <div v-if="loaded && !records.length" class="empty-state">
      <AppIcon name="history" :size="28" />
      <p><strong>Még nincs mentett elemzés.</strong><br>Egy becslés után az Elemzés mentése gombbal őrizheted meg az eredményt.</p>
      <div class="button-row center"><button @click="router.push({ name: 'risk' })">Csődkockázat vizsgálata</button><button @click="router.push({ name: 'cost' })">Költségarány előrejelzése</button></div>
    </div>
    <DataTable v-else class="results-table">
      <thead><tr><th>Mentés</th><th>Feladat</th><th>Modell</th><th>Rekord</th><th>Visszamérés</th><th><span class="sr-only">Megnyitás</span></th></tr></thead>
      <tbody><tr v-for="record in shown" :key="record.id" class="clickable" @click="open(record.id)">
        <td>{{ dateTime(record.saved_at) }}</td><td>{{ taskName(record.task) }}</td><td><strong>{{ modelLabel(record.model) }}</strong></td><td>{{ record.rows }}</td>
        <td><span :class="['tag', { ok: record.evaluated }]">{{ record.evaluated ? 'Visszamérve' : 'Nincs' }}</span></td>
        <td class="row-action"><button class="link-button" @click.stop="open(record.id)">Megnyitás</button></td>
      </tr></tbody>
    </DataTable>
    <p v-if="loaded && records.length && !shown.length" class="empty">Nincs a szűrésnek megfelelő elemzés.</p>
  </section>

  <section v-else class="panel" role="tabpanel">
    <form class="filters" @submit.prevent="search">
      <label class="search wide"><AppIcon name="building" /><span class="sr-only">Állandó vállalati azonosító</span><input v-model="query" type="search" :disabled="busy" placeholder="Pontos company_id, például LENGYEL-5480"></label>
      <button class="primary" :disabled="busy || !query.trim()"><AppIcon name="search" />Keresés</button>
    </form>
    <p class="hint">Csak a company_id-val mentett megfigyelések kapcsolódnak össze, pontos egyezéssel. A megfigyelés dátuma és a mentés időpontja külön szerepel; eltérő modellek pontszámai nem alkotnak egységes idősort.</p>
    <template v-if="history">
      <h2 class="company-title">{{ searchedCompany }}</h2>
      <p v-if="!history.length" class="empty">Nincs mentett megfigyelés ezzel az azonosítóval.</p>
      <template v-else>
        <CompanyTrends :rows="history" />
        <h3>Összes mentett megfigyelés</h3>
        <DataTable class="results-table"><thead><tr><th>Megfigyelés</th><th>Mentés</th><th>Modell / változat</th><th>Eredmény</th><th><span class="sr-only">Elemzés</span></th></tr></thead><tbody>
          <tr v-for="(row, index) in history" :key="index" class="clickable" @click="open(row.analysis_id)">
            <td>{{ row.observation_date ?? 'Nincs megadva' }}</td><td>{{ dateTime(row.saved_at) }}</td><td>{{ modelLabel(row.model) }}<small>{{ row.model_created }}</small></td>
            <td v-if="row.task === 'risk'"><span :class="['tag', { flagged: row.flag }]">{{ row.flag ? 'Jelzett' : 'Nem jelzett' }}</span> <span class="num">{{ fmt(row.score, 4) }}</span></td>
            <td v-else>{{ row.target_year }}: <span class="num">{{ fmt((row.prediction ?? 0) * 100) }}%</span></td>
            <td class="row-action"><button class="link-button" @click.stop="open(row.analysis_id)">Elemzés</button></td>
          </tr></tbody></DataTable>
      </template>
    </template>
  </section>
</template>
