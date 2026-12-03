<script setup lang="ts">
import { computed } from 'vue'
const props = defineProps<{ columns: string[]; targets: string[]; mapping: Record<string, string>; disabled?: boolean; open?: boolean }>()
const emit = defineEmits<{ remap: [key: string, target: string]; reset: [] }>()
const unknown = computed(() => props.columns.filter(key => !props.targets.includes(props.mapping[key] ?? key) && props.mapping[key] !== '__ignore__'))
const changed = computed(() => Object.entries(props.mapping).filter(([key, target]) => key !== target).length)
</script>
<template>
  <details class="mapping" :open="open || unknown.length > 0">
    <summary>Oszlopok hozzárendelése · {{ columns.length }} oszlop<template v-if="unknown.length">, <b class="text-bad">{{ unknown.length }} ismeretlen</b></template><template v-if="changed">, {{ changed }} módosítva</template></summary>
    <p class="hint">Ha a fájlod fejléce eltér, itt rendeld a saját oszlopodat a modell bemenetéhez, a fölösleges oszlopot pedig hagyd ki. Ez csak átnevezés: mértékegységet vagy mutatót nem számít át.</p>
    <div class="mapping-grid">
      <label v-for="key in columns" :key="key" :class="{ unknown: unknown.includes(key) }">
        <span>{{ key }}</span>
        <select :value="mapping[key] ?? key" :disabled="disabled" @change="emit('remap', key, ($event.target as HTMLSelectElement).value)">
          <option v-if="!targets.includes(key)" :value="key">Nincs hozzárendelve</option>
          <option v-for="target in targets" :key="target" :value="target">{{ target }}</option>
          <option value="__ignore__">Oszlop kihagyása</option>
        </select>
      </label>
    </div>
    <button v-if="changed" type="button" class="link-button" :disabled="disabled" @click="emit('reset')">Hozzárendelés visszaállítása</button>
  </details>
</template>
