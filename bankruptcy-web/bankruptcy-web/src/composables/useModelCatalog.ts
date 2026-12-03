import { inject, onMounted, provide, ref, type InjectionKey } from 'vue'
import type { Benchmark, Model } from '../types'
import { request } from '../api'

function createModelCatalog() {
  const catalog = ref<Model[]>([])
  const connecting = ref(false)
  const connectionError = ref('')
  const bench = ref<Benchmark>()
  const benchError = ref('')
  async function connect() {
    connecting.value = true
    connectionError.value = ''
    try {
      const data = await request<{ models: Model[] }>('/api/models')
      catalog.value = data.models
    } catch (cause) {
      connectionError.value = cause instanceof Error ? cause.message : 'Kapcsolódási hiba.'
    } finally {
      connecting.value = false
    }
    try {
      bench.value = await request<Benchmark>('/api/benchmark')
      benchError.value = ''
    } catch {
      benchError.value = 'A korábbi benchmarkeredmények betöltése sikertelen.'
    }
  }

  onMounted(connect)
  return { catalog, connecting, connectionError, bench, benchError, connect }
}

const catalogKey: InjectionKey<ReturnType<typeof createModelCatalog>> = Symbol('modelCatalog')

export function provideModelCatalog() {
  const catalog = createModelCatalog()
  provide(catalogKey, catalog)
  return catalog
}

export function useModelCatalog() {
  const catalog = inject(catalogKey)
  if (!catalog) throw new Error('Model catalog provider is missing')
  return catalog
}
