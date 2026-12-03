<script setup lang="ts">
import type { Model } from '../types'
import { datasetName, format, modelName } from '../utils/format'
defineProps<{ models: Model[]; modelValue: string; disabled?: boolean }>()
defineEmits<{ 'update:modelValue': [id: string] }>()
</script>
<template>
  <fieldset class="model-picker" :disabled="disabled">
    <legend>Modell</legend>
    <label v-for="item in models" :key="item.id" :class="['model-option', { selected: item.id === modelValue }]">
      <input type="radio" name="model" :value="item.id" :checked="item.id === modelValue" @change="$emit('update:modelValue', item.id)">
      <span class="model-option-name">{{ modelName(item.model) }}<small>{{ datasetName(item.dataset) }} · {{ item.columns.length }} bemenet</small></span>
      <span v-if="item.metrics" class="model-option-metrics">
        <span>AP <b>{{ format(item.metrics.average_precision, 2) }}</b></span>
        <span>F1 <b>{{ format(item.metrics.f1, 2) }}</b></span>
      </span>
      <span v-else class="model-option-metrics"><span>{{ item.train_rows }} tanító évpár</span></span>
    </label>
  </fieldset>
</template>
