<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import type { ResultRow } from '../types'
import AppIcon from './ui/AppIcon.vue'
import { format } from '../utils/format'
const props = defineProps<{ row?: ResultRow; task: 'risk' | 'cost'; threshold?: number; model: string; created: string; featureCount?: number }>()
const emit = defineEmits<{ close: [] }>()
const dialog = ref<HTMLDialogElement>()
watch(() => props.row, async row => {
  await nextTick()
  if (row && !dialog.value?.open) dialog.value?.showModal()
  if (!row && dialog.value?.open) dialog.value.close()
})
const maxTerm = computed(() => Math.max(1e-9, ...(props.row?.contributions ?? []).map(term => Math.abs(term.value))))
const gaugeLeft = (value: number | undefined) => `${Math.min(100, Math.max(0, (value ?? 0) * 100))}%`
</script>
<template>
  <dialog ref="dialog" class="drawer" aria-labelledby="drawer-title" @close="emit('close')" @click.self="dialog?.close()">
    <div v-if="row" class="drawer-body">
      <header class="drawer-head">
        <div><h2 id="drawer-title">{{ row.company_id }}</h2><p class="hint">{{ row.row }}. rekord<template v-if="row.observation_date"> · megfigyelés: {{ row.observation_date }}</template></p></div>
        <button class="icon-button" aria-label="Részletek bezárása" @click="dialog?.close()"><AppIcon name="close" /></button>
      </header>

      <template v-if="task === 'risk'">
        <div :class="['verdict', { flagged: row.flag }]">
          <AppIcon :name="row.flag ? 'alert' : 'check'" :size="22" />
          <div><strong>{{ row.flag ? 'Kockázati jelzés' : 'Nincs kockázati jelzés' }}</strong>
            <span>Pontszám {{ format(row.score, 4) }}, a küszöb {{ format(threshold, 4) }}.</span></div>
        </div>
        <div class="gauge" aria-hidden="true"><span class="gauge-zone" :style="{ left: gaugeLeft(threshold) }"></span><span class="gauge-threshold" :style="{ left: gaugeLeft(threshold) }"></span><span :class="['gauge-mark', { flagged: row.flag }]" :style="{ left: gaugeLeft(row.score) }"></span></div>
      </template>
      <div v-else class="cost-compare">
        <div><span>Előző évi arány (referencia)</span><strong>{{ format((row.baseline ?? 0) * 100, 2) }}%</strong></div>
        <div><span>Ridge becslés, {{ row.target_year }}</span><strong>{{ format((row.prediction ?? 0) * 100, 2) }}%</strong></div>
        <div><span>Eltérés</span><strong :class="{ up: (row.change_pp ?? 0) > 0, down: (row.change_pp ?? 0) < 0 }">{{ (row.change_pp ?? 0) > 0 ? '+' : '' }}{{ format(row.change_pp, 2) }} százalékpont</strong></div>
      </div>

      <dl class="facts">
        <div><dt>Pótolt bemeneti érték</dt><dd>{{ row.missing }}<template v-if="featureCount"> / {{ featureCount }}</template></dd></div>
        <div v-if="task === 'risk'"><dt>Tanítási tartományon kívüli mutató</dt><dd>{{ row.outside ?? 0 }}</dd></div>
      </dl>
      <p v-if="row.missing" class="notice compact"><AppIcon name="info" />A hiányzó értékeket a tanításkor rögzített medián pótolta; az eredményt ennek tudatában értelmezd.</p>

      <section v-if="row.contributions?.length" class="contributions">
        <h3>Mi alakította a pontszámot?</h3>
        <p class="hint">A nyers modellpontszám legerősebb hozzájárulásai. Jobbra: növeli, balra: csökkenti. Együttjárást mutatnak, nem ok-okozatot; pótolt bemenet is szerepelhet köztük.</p>
        <div v-for="term in row.contributions" :key="term.name" class="contribution">
          <span class="contribution-name">{{ term.name }}</span>
          <span class="contribution-bar"><i :class="term.value > 0 ? 'pos' : 'neg'" :style="{ width: `${Math.abs(term.value) / maxTerm * 50}%` }"></i></span>
          <strong :class="term.value > 0 ? 'pos' : 'neg'">{{ term.value > 0 ? '+' : '' }}{{ format(term.value) }}</strong>
        </div>
      </section>
      <p v-else-if="task === 'risk'" class="hint">Ehhez a modellhez nem készül rekordszintű magyarázat.</p>
      <p class="drawer-foot">Modell: {{ model }} · változat: {{ created }}</p>
    </div>
  </dialog>
</template>
