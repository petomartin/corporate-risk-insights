<script setup lang="ts">
import { computed } from 'vue'
import DataTable from '../components/DataTable.vue'
import AppIcon from '../components/ui/AppIcon.vue'
import { useModelCatalog } from '../composables/useModelCatalog'
import { modelName, datasetName, format, dateTime } from '../utils/format'
const { catalog, bench, benchError } = useModelCatalog()
const riskModels = computed(() => catalog.value.filter(item => item.task === 'risk'))
const costModels = computed(() => catalog.value.filter(item => item.task === 'cost'))
const riskBench = computed(() => {
  const rows = bench.value?.risk ?? []
  const groups = new Map<string, typeof rows>()
  for (const row of rows) groups.set(String(row.dataset), [...(groups.get(String(row.dataset)) ?? []), row])
  return [...groups.entries()].map(([dataset, items]) => ({
    dataset, items: items.slice().sort((a, b) => Number(b.average_precision) - Number(a.average_precision)),
    best: Math.max(...items.map(item => Number(item.average_precision))),
  }))
})
const costBench = computed(() => (bench.value?.cost ?? []).filter(item => item.split === 'test')
  .sort((a, b) => Number(a.mae_pp) - Number(b.mae_pp)))
const bar = (value: unknown) => `${Math.max(0, Math.min(1, Number(value))) * 100}%`
</script>
<template>
  <p class="lead">A becslésekhez betöltött modellek és a kutatási benchmark mérési eredményei. A teszt AP és F1 a benchmark teszthalmazán mért érték; a küszöb a validációs halmazon választott döntési határ.</p>

  <section class="panel">
    <div class="panel-head"><h2>Betöltött csődkockázati modellek</h2><span class="tag ok">{{ riskModels.length }} modell</span></div>
    <p v-if="!riskModels.length" class="empty">Nincs betöltött csődkockázati modell.</p>
    <DataTable v-else class="results-table">
      <thead><tr><th>Modell</th><th>Adathalmaz</th><th>Teszt AP</th><th>Teszt F1</th><th>Küszöb</th><th>Tanító rekord</th><th>Mentve</th></tr></thead>
      <tbody><tr v-for="item in riskModels" :key="item.id">
        <td><strong>{{ modelName(item.model) }}</strong><small>{{ item.columns.length }} bemeneti oszlop</small></td>
        <td>{{ datasetName(item.dataset) }}</td>
        <td><div class="metric-cell"><span class="metric-bar"><i :style="{ width: bar(item.metrics?.average_precision) }"></i></span><span class="num">{{ format(item.metrics?.average_precision) }}</span></div></td>
        <td><div class="metric-cell"><span class="metric-bar"><i :style="{ width: bar(item.metrics?.f1) }"></i></span><span class="num">{{ format(item.metrics?.f1) }}</span></div></td>
        <td class="num">{{ format(item.threshold, 4) }}</td>
        <td class="num">{{ item.train_rows }}</td>
        <td>{{ dateTime(item.created) }}<details class="inline"><summary>Környezet</summary><p v-for="(value, key) in item.versions" :key="key" class="hint">{{ key }} {{ value }}</p></details></td>
      </tr></tbody>
    </DataTable>
  </section>

  <section v-if="costModels.length" class="panel">
    <div class="panel-head"><h2>Betöltött költségarány-modell</h2></div>
    <div v-for="item in costModels" :key="item.id" class="model-row">
      <div><strong>{{ modelName(item.model) }}</strong><small>{{ item.train_rows }} évpáron illesztett alkalmazási modell · célérték-határ {{ item.cutoff }} · mentve {{ dateTime(item.created) }}</small></div>
      <p class="hint">Az időrendi benchmark mérései alább szerepelnek; az előző évi arány továbbvitele referenciaként minden becslés mellett megjelenik.</p>
    </div>
  </section>

  <p v-if="benchError" role="alert" class="notice"><AppIcon name="info" /><span>{{ benchError }}</span></p>
  <template v-if="bench">
    <section class="panel">
      <div class="panel-head"><div><h2>Benchmark · csődkockázat</h2><p class="hint">Teszthalmazon mért átlagos precizitás (AP) és F1, adathalmazonként AP szerint rendezve. A konstans referencia az alapgyakoriságot mutatja.</p></div></div>
      <div class="bench-grid">
        <div v-for="group in riskBench" :key="group.dataset">
          <h3>{{ datasetName(group.dataset) }}</h3>
          <DataTable class="results-table"><thead><tr><th>Modell</th><th>AP</th><th>F1</th></tr></thead><tbody>
            <tr v-for="row in group.items" :key="String(row.model)" :class="{ best: Number(row.average_precision) === group.best }">
              <td>{{ modelName(String(row.model)) }}</td>
              <td><div class="metric-cell"><span class="metric-bar"><i :style="{ width: bar(row.average_precision) }"></i></span><span class="num">{{ format(Number(row.average_precision)) }}</span></div></td>
              <td class="num">{{ format(Number(row.f1)) }}</td>
            </tr></tbody></DataTable>
        </div>
      </div>
    </section>
    <section class="panel">
      <div class="panel-head"><div><h2>Benchmark · költségarány, időrendi teszt</h2><p class="hint">Kisebb MAE jobb. A Spearman a vállalatok éven belüli sorrendjének egyezését méri.</p></div></div>
      <DataTable class="results-table"><thead><tr><th>Modell</th><th>Évpárok</th><th>MAE (százalékpont)</th><th>Spearman</th></tr></thead><tbody>
        <tr v-for="(row, index) in costBench" :key="String(row.model)" :class="{ best: index === 0 }"><td>{{ modelName(String(row.model)) }}</td><td class="num">{{ row.pairs }}</td><td class="num">{{ format(Number(row.mae_pp)) }}</td><td class="num">{{ format(Number(row.spearman)) }}</td></tr>
      </tbody></DataTable>
    </section>
  </template>
</template>
