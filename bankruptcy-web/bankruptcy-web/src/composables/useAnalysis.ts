import { computed, ref, watch } from 'vue'
import type { Comparison, Result, ResultRow, SavedAnalysis, Validation } from '../types'
import { request, message } from '../api'
import { csv, download } from '../utils/csv'
import { exportResults as downloadResults } from '../utils/exports'
import { useModelCatalog } from './useModelCatalog'
import { navigationBusy } from './useNavigationLock'
import { notify } from './useToast'

export type Step = 1 | 2 | 3
export type SortKey = 'score' | 'company' | 'prediction' | 'change' | 'missing'
const PAGE_SIZE = 20
const MAX_BYTES = 2_000_000

export function useAnalysis(task: 'risk' | 'cost') {
  const view = ref(task)
  const { catalog, connecting, connectionError } = useModelCatalog()
  const selectedModel = ref('')
  const file = ref<File>()
  const pending = navigationBusy
  const pendingLabel = ref('')
  const error = ref('')
  const result = ref<Result>()
  const query = ref('')
  const flaggedOnly = ref(false)
  const page = ref(1)
  const sortKey = ref<SortKey>(task === 'risk' ? 'score' : 'prediction')
  const sortDesc = ref(task === 'risk')
  const selectedRow = ref<ResultRow>()
  const report = ref<Validation>()
  const rawColumns = ref<string[]>([])
  const mapping = ref<Record<string, string>>({})
  const mappingDirty = ref(false)
  const savedId = ref('')
  const comparisons = ref<Comparison[]>([])
  const step = ref<Step>(1)

  const available = computed(() => catalog.value.filter(model => model.task === view.value))
  const model = computed(() => catalog.value.find(item => item.id === selectedModel.value))
  const reachable = computed<Step>(() => result.value ? 3 : file.value ? 2 : 1)

  const value = (row: ResultRow, key: SortKey): number | string => ({
    score: row.score ?? 0, company: row.company_id.toLocaleLowerCase(), prediction: row.prediction ?? 0,
    change: row.change_pp ?? 0, missing: row.missing,
  }[key])
  const filtered = computed(() => {
    const text = query.value.trim().toLocaleLowerCase()
    const rows = (result.value?.rows ?? [])
      .filter(row => !text || row.company_id.toLocaleLowerCase().includes(text) || String(row.row) === text)
      .filter(row => !flaggedOnly.value || row.flag)
    return rows.slice().sort((a, b) => {
      const left = value(a, sortKey.value), right = value(b, sortKey.value)
      const order = typeof left === 'string' ? left.localeCompare(String(right), 'hu') : left - (right as number)
      return (sortDesc.value ? -order : order) || a.row - b.row
    })
  })
  const pages = computed(() => Math.max(1, Math.ceil(filtered.value.length / PAGE_SIZE)))
  const visible = computed(() => filtered.value.slice((page.value - 1) * PAGE_SIZE, page.value * PAGE_SIZE))
  const flagged = computed(() => result.value?.rows.filter(row => row.flag).length ?? 0)
  const incomplete = computed(() => result.value?.rows.filter(row => row.missing > 0).length ?? 0)
  const compareModels = computed(() => catalog.value.filter(m => m.task === 'risk' && m.dataset === model.value?.dataset))
  const mappingTargets = computed(() => [...(model.value?.columns ?? []), ...(view.value === 'risk' ? ['company_id', 'observation_date'] : [])])
  const comparisonRows = computed(() => comparisons.value.find(item => item.result)?.result?.rows ?? [])
  function comparisonRow(item: Comparison, row: number) { return item.result?.rows.find(r => r.row === row) }

  function sortBy(key: SortKey) {
    if (sortKey.value === key) sortDesc.value = !sortDesc.value
    else { sortKey.value = key; sortDesc.value = key !== 'company' }
  }
  function clearResult() {
    savedId.value = ''; comparisons.value = []
    result.value = undefined; selectedRow.value = undefined
    query.value = ''; flaggedOnly.value = false; page.value = 1
    error.value = ''
  }
  function invalidate() { report.value = undefined; clearResult() }

  function endpoint(path: string, id = model.value?.id, fingerprint = report.value?.fingerprint) {
    const params = new URLSearchParams({ model: id ?? '', mapping: JSON.stringify(mapping.value) })
    if (fingerprint) params.set('fingerprint', fingerprint)
    return '/api/' + path + '?' + params.toString()
  }

  async function validateFile() {
    if (!file.value || !model.value || pending.value) return
    invalidate(); mappingDirty.value = false
    pending.value = true; pendingLabel.value = 'Adatok ellenőrzése…'
    try {
      if (file.value.size > MAX_BYTES) throw new Error('A fájl legfeljebb 2 MB lehet. Bonts két kisebb fájlra.')
      report.value = await request<Validation>(endpoint('validate'), { method: 'POST', body: file.value })
      rawColumns.value = report.value.raw_columns
    } catch (e) { error.value = message(e) } finally { pending.value = false; pendingLabel.value = '' }
  }

  async function acceptFile(selectedFile: File | undefined) {
    file.value = selectedFile
    mapping.value = {}; rawColumns.value = []; mappingDirty.value = false; invalidate()
    if (!selectedFile) { step.value = 1; return }
    step.value = 2
    await validateFile()
  }
  function remap(key: string, target: string) {
    mapping.value = { ...mapping.value, [key]: target }
    mappingDirty.value = true
    invalidate()
  }
  function resetMapping() { mapping.value = {}; mappingDirty.value = true; invalidate() }

  async function evaluate() {
    if (!file.value || !model.value || !report.value?.ok || pending.value) return
    clearResult()
    pending.value = true; pendingLabel.value = 'Becslés készítése…'
    try {
      result.value = await request<Result>(endpoint('predict'), {
        method: 'POST', headers: { 'Content-Type': 'application/octet-stream' }, body: file.value,
      })
      step.value = 3
    } catch (e) { error.value = message(e) } finally { pending.value = false; pendingLabel.value = '' }
  }

  async function compare() {
    if (!file.value || !report.value?.ok || pending.value) return
    pending.value = true; error.value = ''; comparisons.value = []
    try {
      for (const [index, item] of compareModels.value.entries()) {
        pendingLabel.value = `Modellek összehasonlítása (${index + 1} / ${compareModels.value.length})…`
        try {
          const data = await request<Result>(endpoint('predict', item.id, ''), { method: 'POST', body: file.value })
          comparisons.value.push({ model: item.id, result: data })
        } catch (e) { comparisons.value.push({ model: item.id, error: message(e) }) }
      }
    } finally { pending.value = false; pendingLabel.value = '' }
  }

  async function saveAnalysis() {
    if (!file.value || !result.value || !report.value?.ok || pending.value || savedId.value) return
    pending.value = true; pendingLabel.value = 'Mentés…'; error.value = ''
    try {
      const saved = await request<SavedAnalysis>(endpoint('save'), { method: 'POST', body: file.value })
      savedId.value = saved.id
      notify('Elemzés elmentve. Az Elemzések és vállalatok oldalon nyitható meg.')
    } catch (e) { error.value = message(e) } finally { pending.value = false; pendingLabel.value = '' }
  }

  function exportComparison() {
    download(csv([['row', 'company_id', 'model', 'model_created', 'score', 'threshold', 'flag'],
      ...comparisons.value.flatMap(item => item.result?.rows.map(row => [row.row, row.company_id, item.model, item.result!.created, row.score, item.result!.threshold, Number(row.flag)]) ?? [])]), 'modell_osszehasonlitas.csv')
  }
  const exportResults = () => downloadResults(result.value)

  function goTo(target: Step) { if (target <= reachable.value && !pending.value) step.value = target }
  function startOver() { void acceptFile(undefined) }

  watch(available, models => {
    if (!models.some(item => item.id === selectedModel.value)) selectedModel.value = models[0]?.id ?? ''
  }, { immediate: true })
  watch(selectedModel, () => {
    mapping.value = {}; rawColumns.value = []; mappingDirty.value = false; invalidate()
    if (file.value && model.value) void validateFile()
  })
  watch([query, flaggedOnly, sortKey, sortDesc], () => { page.value = 1 })

  return {
    view, selectedModel, file, pending, pendingLabel, connecting, connectionError, error, result, query, flaggedOnly, page, sortKey, sortDesc,
    selectedRow, available, model, filtered, pages, visible, flagged, incomplete, report, rawColumns, mapping, mappingDirty,
    savedId, comparisons, compareModels, mappingTargets, comparisonRows, step, reachable,
    remap, resetMapping, validateFile, compare, saveAnalysis, exportComparison, comparisonRow, acceptFile, evaluate,
    exportResults, sortBy, goTo, startOver,
  }
}
