<script setup lang="ts">
import DataTable from './DataTable.vue'
import AppIcon from './ui/AppIcon.vue'
import type { Comparison, ResultRow } from '../types'
import { format, modelLabel } from '../utils/format'
defineProps<{ comparisons: Comparison[]; rows: ResultRow[]; count: number; pending: boolean; rowFor: (item: Comparison, row: number) => ResultRow | undefined }>()
defineEmits<{ run: []; export: [] }>()
</script>
<template>
  <section class="panel">
    <div class="panel-head">
      <div><h2>Többmodelles összehasonlítás</h2><p class="hint">Ugyanezek a sorok a benchmark {{ count }} elérhető modelljével. Mindegyik a saját validációs küszöbével jelez; a pontszámok nem átlagolhatók csődvalószínűséggé.</p></div>
      <div class="button-row">
        <button v-if="rows.length" @click="$emit('export')"><AppIcon name="download" />Összehasonlítás CSV</button>
        <button :class="{ primary: !rows.length }" :disabled="pending" @click="$emit('run')"><AppIcon name="compare" />{{ rows.length ? 'Újrafuttatás' : 'Összehasonlítás futtatása' }}</button>
      </div>
    </div>
    <p v-for="item in comparisons.filter(c => c.error)" :key="item.model" class="notice error compact" role="alert"><AppIcon name="alert" />{{ modelLabel(item.model) }}: {{ item.error }}</p>
    <DataTable v-if="rows.length" class="comparison-table">
      <thead><tr><th>Rekord / vállalat</th><th v-for="item in comparisons" :key="item.model">{{ modelLabel(item.model) }}<small>Küszöb: {{ format(item.result?.threshold, 4) }}</small></th></tr></thead>
      <tbody><tr v-for="row in rows" :key="row.row" :class="{ disagree: new Set(comparisons.filter(c => c.result).map(c => rowFor(c, row.row)?.flag)).size > 1 }">
        <td>{{ row.company_id }}<small>{{ row.row }}. rekord</small></td>
        <td v-for="item in comparisons" :key="item.model">
          <template v-if="rowFor(item, row.row)"><span :class="['tag', { flagged: rowFor(item, row.row)?.flag }]">{{ rowFor(item, row.row)?.flag ? 'Jelzett' : 'Nem jelzett' }}</span> <span class="num">{{ format(rowFor(item, row.row)?.score, 4) }}</span></template>
          <small v-else>Nem készült becslés</small>
        </td>
      </tr></tbody>
    </DataTable>
    <p v-if="rows.length" class="hint">Kiemelve: a modellek eltérő jelzést adnak.</p>
  </section>
</template>
