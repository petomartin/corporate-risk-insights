<script setup lang="ts">
import { computed } from 'vue'
import type { Comparison, Result } from '../types'
import AppIcon from './ui/AppIcon.vue'
const props = defineProps<{ result: Result; featureCount: number; comparisons: Comparison[]; expectedModels: number }>()
const flagged = computed(() => props.result.rows.filter(row => row.flag).length)
const highMissing = computed(() => props.result.rows.filter(row => row.missing / Math.max(1, props.featureCount) >= 0.2))
const outside = computed(() => props.result.rows.filter(row => (row.outside ?? 0) > 0).length)
const successful = computed(() => props.comparisons.filter(item => item.result))
const comparable = computed(() => props.result.rows.map(row => {
  const matches = successful.value.map(item => item.result!.rows.find(other => other.row === row.row && other.company_id === row.company_id))
  return { row, matches }
}).filter(item => item.matches.length >= 2 && item.matches.every(Boolean)))
const disagreements = computed(() => comparable.value.filter(item => new Set(item.matches.map(row => row!.flag)).size > 1))
const costIncrease = computed(() => props.result.rows.filter(row => (row.change_pp ?? 0) > 0).length)
</script>
<template>
  <section class="panel executive-summary" aria-live="polite">
    <h2>Vezetői összefoglaló</h2>
    <ul class="summary-points">
      <li v-if="result.task === 'risk'" :class="flagged ? 'warn' : 'ok'"><AppIcon :name="flagged ? 'alert' : 'check'" />
        <span><strong>{{ result.rows.length }} megfigyelésből {{ flagged }} kapott kockázati jelzést</strong> a modell küszöbe alapján.</span></li>
      <li v-else :class="costIncrease ? 'warn' : 'ok'"><AppIcon name="cost" />
        <span><strong>{{ result.rows.length }} vállalatból {{ costIncrease }} esetében magasabb költségarányt jelez a modell</strong> az előző évi aránynál.</span></li>
      <li v-if="result.task === 'risk'" :class="outside ? 'warn' : 'ok'"><AppIcon name="info" />
        <span>{{ outside }} rekordnál legalább egy mutató kívül esik a tanítási tartományon.</span></li>
      <li :class="highMissing.length ? 'warn' : 'ok'"><AppIcon name="info" />
        <span>{{ highMissing.length }} rekordnál a bemenetek legalább 20%-át pótolni kellett (az összefoglaló adatminőségi jelzési határa).</span></li>
      <li v-if="result.task === 'risk' && successful.length >= 2" :class="disagreements.length ? 'warn' : 'ok'"><AppIcon name="compare" />
        <span>{{ successful.length }} / {{ expectedModels }} modell eredménye érhető el; {{ comparable.length }} közös rekordból <strong>{{ disagreements.length }} esetében eltér a jelzés.</strong></span></li>
    </ul>
    <details v-if="highMissing.length"><summary>Adatpótlást igénylő megfigyelések ({{ highMissing.length }})</summary><ul class="plain-list"><li v-for="row in highMissing" :key="row.row">{{ row.row }}. rekord · {{ row.company_id }} · {{ row.missing }} / {{ featureCount }} pótolt bemenet</li></ul></details>
    <details v-if="disagreements.length"><summary>Eltérően megítélt megfigyelések ({{ disagreements.length }})</summary><ul class="plain-list"><li v-for="item in disagreements" :key="item.row.row">{{ item.row.row }}. rekord · {{ item.row.company_id }}</li></ul></details>
    <p v-if="result.task === 'risk' && successful.length < 2 && expectedModels > 1" class="hint">A modellek közötti eltérésekhez futtasd lent a többmodelles összehasonlítást.</p>
  </section>
</template>
