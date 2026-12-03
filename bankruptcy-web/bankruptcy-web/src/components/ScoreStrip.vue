<script setup lang="ts">
import { computed } from 'vue'
import type { ResultRow } from '../types'
import { format } from '../utils/format'
const props = defineProps<{ rows: ResultRow[]; threshold: number; selected?: number }>()
const emit = defineEmits<{ pick: [row: ResultRow] }>()
const W = 900, L = 16, R = 16
const x = (score: number) => L + Math.min(1, Math.max(0, score)) * (W - L - R)
const y = (row: number) => 22 + ((row * 37) % 29)
const marks = computed(() => props.rows.map(row => ({ row, cx: x(row.score ?? 0), cy: y(row.row) })))
const above = computed(() => props.rows.filter(row => row.flag).length)
</script>
<template>
  <figure class="score-strip">
    <svg :viewBox="`0 0 ${W} 92`" role="img" :aria-label="`${rows.length} rekord pontszáma; ${above} a ${format(threshold, 4)} küszöb felett`">
      <rect :x="x(threshold)" y="12" :width="x(1) - x(threshold)" height="48" class="zone-flag" />
      <line :x1="L" :x2="W - R" y1="60" y2="60" class="axis" />
      <g v-for="tick in [0, 0.25, 0.5, 0.75, 1]" :key="tick">
        <line :x1="x(tick)" :x2="x(tick)" y1="60" y2="65" class="axis" />
        <text :x="x(tick)" y="80" :text-anchor="tick === 0 ? 'start' : tick === 1 ? 'end' : 'middle'">{{ format(tick, 2) }}</text>
      </g>
      <line :x1="x(threshold)" :x2="x(threshold)" y1="6" y2="64" class="threshold" />
      <text :x="x(threshold) + 6" y="14" class="threshold-label">küszöb {{ format(threshold, 3) }}</text>
      <circle v-for="mark in marks" :key="mark.row.row" :cx="mark.cx" :cy="mark.cy" :r="mark.row.row === selected ? 7 : 5"
        :class="['mark', { flagged: mark.row.flag, selected: mark.row.row === selected }]" @click="emit('pick', mark.row)">
        <title>{{ mark.row.company_id }} · {{ format(mark.row.score, 4) }}</title>
      </circle>
    </svg>
    <figcaption>Minden pont egy rekord. A sötétített sáv a döntési küszöb feletti, jelzett tartomány. Pontra kattintva megnyílnak a részletek.</figcaption>
  </figure>
</template>
