<script setup lang="ts">
import type { View } from '../types'
import AppIcon from './ui/AppIcon.vue'
defineProps<{ view: View; disabled: boolean }>()
defineEmits<{ select: [view: View] }>()
const groups: { label: string; items: { value: View; label: string; icon: string }[] }[] = [
  { label: 'Áttekintés', items: [{ value: 'home', label: 'Kezdőlap', icon: 'home' }] },
  { label: 'Új elemzés', items: [
    { value: 'risk', label: 'Csődkockázat', icon: 'risk' },
    { value: 'cost', label: 'Költségarány', icon: 'cost' },
  ] },
  { label: 'Nyilvántartás', items: [
    { value: 'history', label: 'Elemzések és vállalatok', icon: 'history' },
    { value: 'models', label: 'Modellek és mérések', icon: 'models' },
  ] },
]
</script>
<template>
  <nav aria-label="Főmenü">
    <div v-for="group in groups" :key="group.label" class="nav-group">
      <span class="nav-label">{{ group.label }}</span>
      <button v-for="item in group.items" :key="item.value" :disabled="disabled"
        :aria-current="view === item.value ? 'page' : undefined" @click="$emit('select', item.value)">
        <AppIcon :name="item.icon" />{{ item.label }}
      </button>
    </div>
  </nav>
</template>
