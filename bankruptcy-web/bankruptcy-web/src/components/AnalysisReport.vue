<script setup lang="ts">
import type { SavedAnalysis } from '../types'
import { fmt } from '../utils/format'
defineProps<{ analysis: SavedAnalysis }>()
</script>
<template>
  <article class="print-report">
    <h1>Vállalati elemzési jelentés</h1>
    <p>Elemzés: {{ analysis.id }}<br>Mentés: {{ analysis.saved_at }}<br>Modell: {{ analysis.model }}<br>Modellváltozat: {{ analysis.model_created }}</p>
    <p>{{ analysis.result.rows.length }} eredményrekord · {{ analysis.validation.warning_count }} adatminőségi figyelmeztetés</p>
    <p v-if="analysis.task === 'risk'">Döntési küszöb: {{ analysis.result.threshold }}. A modellpontszám kalibráció nélkül nem közvetlen csődvalószínűség.</p>
    <p v-else>A becslés a következő üzleti év költség / árbevétel aránya. A referencia az utolsó ismert arány.</p>
    <table><thead><tr><th>Rekord / vállalat</th><th>Megfigyelés</th><template v-if="analysis.task === 'risk'"><th>Pontszám</th><th>Jelzés</th></template><template v-else><th>Célév</th><th>Referencia</th><th>Becslés</th></template><th>Pótolt bemenet</th></tr></thead><tbody>
      <tr v-for="row in analysis.result.rows" :key="row.row"><td>{{ row.row }} / {{ row.company_id }}</td><td>{{ row.observation_date ?? 'Nincs megadva' }}</td><template v-if="analysis.task === 'risk'"><td>{{ fmt(row.score, 4) }}</td><td>{{ row.flag ? 'Jelzett' : 'Nem jelzett' }}</td></template><template v-else><td>{{ row.target_year }}</td><td>{{ fmt((row.baseline ?? 0) * 100) }}%</td><td>{{ fmt((row.prediction ?? 0) * 100) }}%</td></template><td>{{ row.missing }}</td></tr>
    </tbody></table>
    <template v-if="analysis.evaluation"><h2>Utólagos visszamérés</h2><p>{{ analysis.evaluation.matched }} / {{ analysis.evaluation.total }} rekord · {{ analysis.evaluation.evaluated_at }}</p><p v-for="(value,key) in analysis.evaluation.metrics" :key="key">{{ key }}: {{ fmt(value, 4) }}</p></template>
    <h2>Értelmezési korlát</h2><p>Az eredmény a megadott adatokra és a megjelölt modellváltozatra vonatkozik. A feltöltött adatok ellenőrzése a formátumot és a feldolgozhatóságot vizsgálja; a modell új vállalatokra való általánosíthatóságát nem igazolja.</p>
  </article>
</template>
