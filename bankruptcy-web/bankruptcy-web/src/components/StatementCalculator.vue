<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { request, message } from '../api'
import { download } from '../utils/csv'
import AppIcon from './ui/AppIcon.vue'
const props = defineProps<{ disabled: boolean }>()
const emit = defineEmits<{ prepared: [file: File] }>()
const fields = ref<Record<string,string>>({})
const values = ref<Record<string,string>>({})
const company = ref('')
const observed = ref('')
const pending = ref(false)
const error = ref('')
interface Calculation { computed: number; csv: string; entries: {key:string; value:number|null; formula:string; reason:string}[] }
const calculation = ref<Calculation>()
const snapshot = computed(() => JSON.stringify({company_id: company.value, observation_date: observed.value, values: values.value}))
watch(snapshot, () => { calculation.value = undefined })
onMounted(async () => {
  try { fields.value = (await request<{fields:Record<string,string>}>('/api/statement-ratios')).fields }
  catch (cause) { error.value = message(cause) }
})
async function calculate() {
  if (pending.value || props.disabled) return
  pending.value = true; error.value = ''; calculation.value = undefined
  const submitted = snapshot.value
  try {
    const result = await request<Calculation>('/api/statement-ratios', {
      method:'POST', headers:{'Content-Type':'application/json'}, body:submitted,
    })
    if (submitted === snapshot.value) calculation.value = result
  } catch (cause) { error.value = message(cause) }
  finally { pending.value = false }
}
function useFile() {
  if (!calculation.value || props.disabled) return
  emit('prepared', new File([calculation.value.csv], 'szamitott_lengyel_mutatok.csv', {type:'text/csv'}))
}
</script>
<template>
  <details class="tool statement-calculator">
    <summary><AppIcon name="calc" /><span>Mutatók számítása éves beszámolóból<small>Nincs kész mutatótáblád? Számold ki a támogatott mutatókat beszámolótételekből.</small></span></summary>
    <p>Azonos vállalat azonos üzleti évére és beszámolókörére vonatkozó adatokat adj meg. Minden pénzösszeg azonos pénznemben és egységben szerepeljen. Az előző évi árbevétel összehasonlítható, közvetlenül megelőző üzleti év legyen.</p>
    <p class="hint">A lengyel benchmark 64 bemenetéből legfeljebb 28 számítható itt. A további mutatók üresen kerülnek a CSV-be. A mutatószótár alapján pótolhatók, vagy becsléskor a modell mediánpótlása kezeli őket. A magyar beszámolótételek megfeleltetését ellenőrizd.</p>
    <fieldset :disabled="disabled || pending">
      <label>Vállalati azonosító<input v-model="company" type="text"></label>
      <label>Megfigyelési dátum (opcionális)<input v-model="observed" type="date"></label>
      <div class="statement-grid"><label v-for="(label,key) in fields" :key="key">{{ label }}<input v-model="values[key]" type="text" inputmode="decimal" placeholder="Üres = nincs megadva"></label></div>
      <button type="button" class="primary" :disabled="!company.trim() || !Object.keys(fields).length" @click="calculate"><AppIcon name="calc" />Mutatók kiszámítása</button>
    </fieldset>
    <p v-if="pending" role="status">Számítás…</p><p v-if="error" role="alert" class="notice error">{{ error }}</p>
    <template v-if="calculation">
      <p role="status"><strong>{{ calculation.computed }} / 64 mutató kiszámítva.</strong> {{ 64 - calculation.computed }} bemenet további adatot igényel.</p>
      <div class="button-row"><button type="button" :disabled="disabled || !calculation.computed" @click="download(calculation.csv, 'szamitott_lengyel_mutatok.csv')"><AppIcon name="download" />CSV letöltése és kiegészítése</button><button type="button" class="primary" :disabled="disabled || !calculation.computed" @click="useFile">Átadás az adatellenőrzéshez<AppIcon name="next" /></button></div>
      <div class="table-wrap calculator-table"><table><thead><tr><th>Mutató</th><th>Érték</th><th>Számítás / hiányzó adat</th></tr></thead><tbody><tr v-for="entry in calculation.entries" :key="entry.key"><td>{{ entry.key }}</td><td>{{ entry.value?.toLocaleString('hu-HU', {maximumSignificantDigits:7}) ?? '—' }}</td><td>{{ entry.reason }}<small>{{ entry.formula }}</small></td></tr></tbody></table></div>
    </template>
  </details>
</template>
