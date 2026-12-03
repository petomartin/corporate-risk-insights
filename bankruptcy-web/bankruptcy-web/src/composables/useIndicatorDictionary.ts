import { computed, ref, watch } from 'vue'
import { message, request } from '../api'
import type { Ref } from 'vue'

export function useIndicatorDictionary(model: Ref<string>) {
  interface Entry { key: string; label: string; formula: string; unit: string; example: string | number | null; note: string; source: string | null }
  const entries = ref<Entry[]>([]), query = ref(''), error = ref(''), loading = ref(false)
  const filtered = computed(() => entries.value.filter(e => [e.key,e.label,e.formula].join(' ').toLocaleLowerCase().includes(query.value.toLocaleLowerCase())))
  watch(() => model.value, async (model, _, cleanup) => {
    const controller = new AbortController(); cleanup(() => controller.abort())
    entries.value = []; error.value = ''; loading.value = true
    try { entries.value = (await request<{ entries: Entry[] }>('/api/dictionary?model=' + encodeURIComponent(model), { signal: controller.signal })).entries }
    catch (e) { if (!controller.signal.aborted) error.value = message(e) }
    finally { if (!controller.signal.aborted) loading.value = false }
  }, { immediate: true })
  return { entries, query, error, loading, filtered }
}
