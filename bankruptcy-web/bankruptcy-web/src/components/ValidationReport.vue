<script setup lang="ts">
import { computed, ref } from 'vue'
import DataTable from './DataTable.vue'
import AppIcon from './ui/AppIcon.vue'
import type { Validation } from '../types'
const props = defineProps<{ report: Validation }>()
const level = ref<'all' | 'error' | 'warning'>(props.report.error_count ? 'error' : 'all')
const issues = computed(() => props.report.issues.filter(issue => level.value === 'all' || issue.level === level.value))
const problemFields = computed(() => props.report.field_stats.filter(field => field.missing || field.invalid || field.outside))
</script>
<template>
  <section class="validation" aria-live="polite">
    <div :class="['status-banner', report.ok ? 'ok' : 'bad']">
      <AppIcon :name="report.ok ? 'check' : 'alert'" :size="24" />
      <div>
        <strong v-if="report.ok">Az adatok becslésre alkalmasak</strong>
        <strong v-else>{{ report.error_count }} hibát javítani kell a becslés előtt</strong>
        <span v-if="report.ok && report.warning_count">{{ report.warning_count }} figyelmeztetés mellett a becslés indítható. Érdemes átnézni őket.</span>
        <span v-else-if="report.ok">Nem találtunk hibát vagy figyelmeztetést.</span>
        <span v-else>Javítsd a fájlt, vagy rendeld hozzá az oszlopokat, majd ellenőrizd újra.</span>
      </div>
    </div>
    <dl class="mini-stats">
      <div><dt>Adatsor</dt><dd>{{ report.rows }}</dd></div>
      <div :class="{ bad: report.error_count }"><dt>Hiba</dt><dd>{{ report.error_count }}</dd></div>
      <div :class="{ warn: report.warning_count }"><dt>Figyelmeztetés</dt><dd>{{ report.warning_count }}</dd></div>
      <div><dt>Hiányzó számérték</dt><dd>{{ report.missing_cells }}</dd></div>
      <div><dt>Tartományon kívüli</dt><dd>{{ report.outside_cells }}</dd></div>
    </dl>

    <template v-if="report.issues.length">
      <div class="segmented" role="group" aria-label="Jelzések szűrése">
        <button :aria-pressed="level === 'all'" @click="level = 'all'">Összes</button>
        <button :aria-pressed="level === 'error'" :disabled="!report.error_count" @click="level = 'error'">Hibák ({{ report.error_count }})</button>
        <button :aria-pressed="level === 'warning'" :disabled="!report.warning_count" @click="level = 'warning'">Figyelmeztetések ({{ report.warning_count }})</button>
      </div>
      <DataTable class="validation-table"><thead><tr><th>Szint</th><th>Rekord</th><th>Oszlop</th><th>Teendő / jelzés</th></tr></thead><tbody>
        <tr v-for="(issue, index) in issues" :key="index">
          <td><span :class="['tag', issue.level === 'error' ? 'bad' : 'warn']">{{ issue.level === 'error' ? 'Hiba' : 'Figyelmeztetés' }}</span></td>
          <td>{{ issue.row ?? '—' }}</td><td>{{ issue.column ?? '—' }}</td><td>{{ issue.message }}</td>
        </tr></tbody></DataTable>
      <p class="hint">Legfeljebb az első 200 jelzés látható. A rekordsorszám a fejléc nélküli adatsort jelöli.</p>
    </template>

    <details v-if="problemFields.length"><summary>Minőség oszloponként ({{ problemFields.length }} érintett oszlop)</summary>
      <DataTable class="validation-table"><thead><tr><th>Oszlop</th><th>Hiányzó</th><th>Hibás szám</th><th>Tanítási tartományon kívül</th></tr></thead><tbody>
        <tr v-for="field in problemFields" :key="field.column"><td>{{ field.column }}</td><td>{{ field.missing }}</td><td>{{ field.invalid }}</td><td>{{ field.outside }}</td></tr></tbody></DataTable>
    </details>
    <details v-if="report.preview.length"><summary>Adatelőnézet · első 5 sor</summary>
      <DataTable><thead><tr><th v-for="key in report.columns" :key="key">{{ key }}</th></tr></thead><tbody><tr v-for="(row, index) in report.preview" :key="index"><td v-for="key in report.columns" :key="key">{{ row[key] || '∅' }}</td></tr></tbody></DataTable>
    </details>
    <p class="hint">A formai ellenőrzés nem igazolja a pénzügyi adatok tartalmi helyességét, sem a modell alkalmazhatóságát az adott vállalatra.</p>
  </section>
</template>
