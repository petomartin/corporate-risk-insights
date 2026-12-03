<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import type { ResultRow } from '../types'
import { modelLabel } from '../utils/format'
interface Observation extends ResultRow {
  model: string; model_created: string; task: string; saved_at: string
  analysis_id: string; actual_ratio?: number | null
}
const props = defineProps<{rows:Observation[]}>()
const selected = ref('')
const key = (row:Observation) => JSON.stringify([row.task,row.model,row.model_created])
const groups = computed(() => [...new Map(props.rows.map(row => [key(row),row])).entries()])
watch(groups, entries => {
  if (!entries.some(([id])=>id===selected.value)) selected.value=entries[0]?.[0] ?? ''
}, {immediate:true})
const observations = computed(() => props.rows.filter(row=>key(row)===selected.value))
const cost = computed(()=>observations.value[0]?.task==='cost')
const dated = computed(()=>observations.value.filter(row=>cost.value ? Number.isInteger(row.target_year) : Boolean(row.observation_date && Number.isFinite(Date.parse(row.observation_date)))))
const period = (row:Observation) => cost.value ? String(row.target_year) : row.observation_date!
const points = computed(()=>{
  const latest = new Map<string,Observation>()
  for(const row of [...dated.value].sort((a,b)=>a.saved_at.localeCompare(b.saved_at)||a.analysis_id.localeCompare(b.analysis_id)||a.row-b.row)) latest.set(period(row),row)
  return [...latest.values()].sort((a,b)=>period(a).localeCompare(period(b)))
})
const series = computed(()=>cost.value ? [
  {key:'baseline', label:'Referencia', color:'#7a8c88'},
  {key:'prediction', label:'Becsült költségarány', color:'#0f7468'},
  {key:'actual_ratio', label:'Tényleges költségarány', color:'#b0520e'},
] : [{key:'score',label:'Kockázati pontszám',color:'#0f7468'}])
function value(row:Observation, field:string):number|null {
  const raw = row[field as keyof Observation]
  return typeof raw==='number' && Number.isFinite(raw) ? raw*(cost.value ? 100 : 1) : null
}
const values = computed(()=>points.value.flatMap(row=>series.value.map(item=>value(row,item.key)).filter((v):v is number=>v!==null)))
const min = computed(()=>Math.min(0,...values.value))
const max = computed(()=>cost.value ? Math.max(1,...values.value)*1.1 : 1)
const time = (row:Observation)=>cost.value ? row.target_year! : Date.parse(row.observation_date!)
function x(row:Observation) {
  const first=points.value[0],last=points.value.at(-1)
  if(!first||!last||time(first)===time(last))return 380
  return 70+(time(row)-time(first))/(time(last)-time(first))*620
}
const y = (v:number)=>250-(v-min.value)/(max.value-min.value)*200
function path(field:string) {
  let connected=false
  return points.value.map(row=>{
    const v=value(row,field)
    if(v===null){connected=false;return ''}
    const command=connected?'L':'M';connected=true
    return `${command}${x(row)},${y(v)}`
  }).join(' ')
}
const display=(v:number|null)=>v===null?'—':v.toLocaleString('hu-HU',{maximumFractionDigits:3})+(cost.value?'%':'')
</script>
<template>
  <section v-if="groups.length" class="company-trends">
    <h3>Vállalati trendek</h3>
    <label>Modell és változat<select v-model="selected"><option v-for="[id,row] in groups" :key="id" :value="id">{{ modelLabel(row.model) }} · {{ row.model_created }}</option></select></label>
    <p class="hint">{{ cost ? 'A vízszintes tengely a célüzleti évet mutatja.' : 'A vízszintes tengely a megadott megfigyelési dátumot mutatja.' }} Minden modellváltozat külön választható.</p>
    <p v-if="observations.length>dated.length" class="notice">{{ observations.length-dated.length }} megfigyelés dátum hiányában nem ábrázolható.</p>
    <p v-if="dated.length>points.length" class="hint">{{ dated.length-points.length }} ismételt megfigyelésből időszakonként a legutóbb mentett szerepel. Az összes mentés az előzménytáblában elérhető.</p>
    <p v-if="!points.length">Még nincs dátummal rendelkező megfigyelés.</p>
    <template v-else>
      <p v-if="points.length===1" class="hint">Egy megfigyelés látható. A változáshoz további időszak mentése szükséges.</p>
      <ul class="chart-legend"><li v-for="item in series" :key="item.key"><span :style="{background:item.color}"></span>{{ item.label }}</li></ul>
      <svg viewBox="0 0 760 310" role="img" :aria-label="cost ? 'Költségarányok időbeli alakulása, részletes adatok az alábbi táblában' : 'Kockázati pontszám időbeli alakulása, részletes adatok az alábbi táblában'">
        <g v-for="step in [0,1,2,3,4]" :key="step"><line x1="70" x2="690" :y1="50+step*50" :y2="50+step*50" stroke="#dce4e2"/><text x="62" :y="54+step*50" text-anchor="end">{{ display(max-(max-min)*step/4) }}</text></g>
        <g v-for="item in series" :key="item.key"><path :d="path(item.key)" fill="none" :stroke="item.color" stroke-width="2"/><template v-for="row in points" :key="row.analysis_id+':'+row.row"><circle v-if="value(row,item.key)!==null" :cx="x(row)" :cy="y(value(row,item.key)!)" r="4" :fill="item.color"><title>{{ period(row) }} · {{ item.label }} · {{ display(value(row,item.key)) }}</title></circle></template></g>
        <text x="70" y="282">{{ period(points[0]!) }}</text><text v-if="points.length>1" x="690" y="282" text-anchor="end">{{ period(points[points.length-1]!) }}</text>
      </svg>
      <div class="table-wrap"><table><thead><tr><th>{{ cost?'Célüzleti év':'Megfigyelés' }}</th><th v-for="item in series" :key="item.key">{{ item.label }}</th></tr></thead><tbody><tr v-for="row in points" :key="row.analysis_id+':'+row.row"><td>{{ period(row) }}</td><td v-for="item in series" :key="item.key">{{ display(value(row,item.key)) }}</td></tr></tbody></table></div>
    </template>
  </section>
</template>
