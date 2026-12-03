<script setup lang="ts">
import { ref } from 'vue'
import AppIcon from './ui/AppIcon.vue'
import { fileSize } from '../utils/format'
const props = defineProps<{ file?: File; disabled?: boolean; label?: string; hint?: string }>()
const emit = defineEmits<{ select: [file: File] }>()
const input = ref<HTMLInputElement>()
const over = ref(false)
function pick(event: Event) {
  const target = event.target as HTMLInputElement
  const chosen = target.files?.[0]
  target.value = ''
  if (chosen) emit('select', chosen)
}
function drop(event: DragEvent) {
  over.value = false
  if (props.disabled) return
  const chosen = event.dataTransfer?.files?.[0]
  if (chosen) emit('select', chosen)
}
</script>
<template>
  <label :class="['file-drop', { over, filled: !!file, disabled }]"
    @dragover.prevent="over = !disabled" @dragleave.prevent="over = false" @drop.prevent="drop">
    <input ref="input" type="file" accept=".csv,text/csv" :disabled="disabled" @change="pick">
    <span class="file-drop-icon"><AppIcon :name="file ? 'file' : 'upload'" :size="24" /></span>
    <span v-if="file" class="file-drop-text"><strong>{{ file.name }}</strong><small>{{ fileSize(file.size) }} · kattints vagy húzz ide másik fájlt a cseréhez</small></span>
    <span v-else class="file-drop-text"><strong>{{ label ?? 'Húzd ide a CSV-fájlt, vagy kattints a tallózáshoz' }}</strong><small>{{ hint ?? 'UTF-8 CSV · legfeljebb 2 MB és 1000 adatsor' }}</small></span>
  </label>
</template>
