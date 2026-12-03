<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import AppIcon from '../components/ui/AppIcon.vue'
import { request } from '../api'
import type { SavedListItem } from '../types'
import { useModelCatalog } from '../composables/useModelCatalog'
import { dateTime, modelLabel, taskName } from '../utils/format'
const { catalog } = useModelCatalog()
const recent = ref<SavedListItem[]>([])
const loaded = ref(false)
const count = (task: 'risk' | 'cost') => catalog.value.filter(model => model.task === task).length
const riskModels = computed(() => count('risk'))
const costModels = computed(() => count('cost'))
onMounted(async () => {
  try { recent.value = (await request<{ analyses: SavedListItem[] }>('/api/analyses')).analyses.slice(0, 5) }
  catch { recent.value = [] } finally { loaded.value = true }
})
</script>
<template>
  <p class="lead">Mit szeretnél megvizsgálni? Válassz feladatot; a rendszer lépésenként végigvezet az adatok feltöltésén, ellenőrzésén és az eredmények értelmezésén.</p>
  <div class="task-choice">
    <RouterLink :to="{ name: 'risk' }" class="task-card">
      <span class="task-icon risk"><AppIcon name="risk" :size="26" /></span>
      <span class="task-text"><strong>Csődkockázat vizsgálata</strong>
        Pénzügyi mutatók alapján kockázati pontszám és jelzés minden vállalati megfigyelésre.</span>
      <span class="task-meta">{{ riskModels }} betöltött modell · lengyel és tajvani benchmark</span>
    </RouterLink>
    <RouterLink :to="{ name: 'cost' }" class="task-card">
      <span class="task-icon cost"><AppIcon name="cost" :size="26" /></span>
      <span class="task-text"><strong>Költségarány előrejelzése</strong>
        A következő üzleti év költség / árbevétel arányának becslése az előző évi arány mellett.</span>
      <span class="task-meta">{{ costModels }} betöltött modell · Ridge és referencia</span>
    </RouterLink>
  </div>

  <div class="home-grid">
    <section class="panel">
      <div class="panel-head"><h2>Legutóbbi mentett elemzések</h2><RouterLink :to="{ name: 'history' }">Összes elemzés</RouterLink></div>
      <p v-if="loaded && !recent.length" class="empty">Még nincs mentett elemzés. Egy becslés után az <strong>Elemzés mentése</strong> gombbal őrizheted meg az eredményt.</p>
      <ul v-else class="recent-list">
        <li v-for="item in recent" :key="item.id">
          <RouterLink :to="{ name: 'analysis', params: { id: item.id } }">
            <span><strong>{{ modelLabel(item.model) }}</strong><small>{{ taskName(item.task) }} · {{ item.rows }} rekord</small></span>
            <span class="recent-side"><small>{{ dateTime(item.saved_at) }}</small><span v-if="item.evaluated" class="tag ok">Visszamérve</span></span>
          </RouterLink>
        </li>
      </ul>
    </section>
    <section class="panel how">
      <h2>Így működik</h2>
      <ol class="steps-list">
        <li><strong>Adatok</strong> Válassz modellt, és tölts fel egy CSV-fájlt. Sablon és példafájl is letölthető.</li>
        <li><strong>Ellenőrzés</strong> A rendszer azonnal ellenőrzi a fájlt, és soronként jelzi a hibákat.</li>
        <li><strong>Eredmények</strong> Pontszámok, jelzések, magyarázatok; az elemzés menthető és később visszamérhető.</li>
      </ol>
      <p class="hint">A pontszám a modell kimenete, kalibráció nélkül nem közvetlen csődvalószínűség. Az eredmény döntéstámogatás, nem döntés.</p>
    </section>
  </div>
</template>
