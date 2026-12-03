<script setup lang="ts">
import DataTable from './DataTable.vue'
import AppIcon from './ui/AppIcon.vue'

import { useIndicatorDictionary } from '../composables/useIndicatorDictionary'
import { toRef } from 'vue'
const props = defineProps<{ model: string }>()
const { entries, query, error, loading, filtered } = useIndicatorDictionary(toRef(props, 'model'))
</script>
<template>
  <details class="tool"><summary><AppIcon name="book" /><span>Mutatószótár<small>Minden bemenet jelentése, számítása és mértékegysége</small></span></summary>
    <p class="hint">A szótár segít a mezők értelmezésében. Az oszlop átnevezése nem számítja át az értékét. A benchmark skáláját és definícióját is követni kell. A példák szemléltető értékek, nem ajánlott tartományok.</p>
    <p class="hint">Csődkockázatnál opcionális a company_id (állandó vállalati azonosító) és az observation_date (ÉÉÉÉ-HH-NN). Vállalati előzményhez használd következetesen ugyanazt az azonosítót.</p>
    <p class="hint">Forrás: UCI Machine Learning Repository, Tomczak (2016), Polish Companies Bankruptcy; Taiwanese Bankruptcy Prediction (2020). <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener noreferrer">CC BY 4.0</a>. Magyar megnevezések és kiegészítő megjegyzések: a projekt saját feldolgozása.</p>
    <label class="search"><AppIcon name="search" /><span class="sr-only">Keresés a mutatók között</span><input type="search" v-model="query" placeholder="Keresés: például Attr21 vagy árbevétel"></label>
    <p v-if="loading" role="status">Szótár betöltése…</p><p v-if="error" role="alert" class="notice error">{{ error }}</p>
    <DataTable class="dictionary-table"><thead><tr><th>CSV-oszlop / jelentés</th><th>Számítás / értelmezés</th><th>Egység / példa</th></tr></thead><tbody>
      <tr v-for="entry in filtered" :key="entry.key"><td><strong>{{ entry.key }}</strong><p>{{ entry.label }}</p></td><td>{{ entry.formula }}<p class="hint">{{ entry.note }}</p><a v-if="entry.source" :href="entry.source" target="_blank" rel="noopener noreferrer">Forrás: UCI</a></td><td>{{ entry.unit }}<small>Példa: {{ entry.example ?? '—' }}</small></td></tr>
    </tbody></DataTable><p v-if="!filtered.length && !loading && !error">Nincs találat.</p>
  </details>
</template>
