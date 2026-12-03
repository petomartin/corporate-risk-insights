import { onMounted, ref, watch, type Ref } from 'vue'
import { message, request } from '../api'
import { csv, download } from '../utils/csv'
import type { Evaluation, ResultRow, SavedAnalysis, SavedListItem } from '../types'
import { notify } from './useToast'

export type CompanyObservation = ResultRow & {
  model: string; model_created: string; saved_at: string; analysis_id: string; task: string; actual_ratio?: number | null
}

export const metricNames: Record<string, string> = {
  n: 'Rekordok', positives: 'Csődös rekordok', prevalence: 'Csődarány', average_precision: 'Átlagos precizitás (AP)', roc_auc: 'ROC AUC',
  accuracy: 'Pontosság', precision: 'Precizitás', recall: 'Visszahívás', f1: 'F1', tn: 'Helyes negatív', fp: 'Téves riasztás',
  fn: 'Elmulasztott csőd', tp: 'Helyes pozitív', mae_pp: 'MAE (százalékpont)', rmse_pp: 'RMSE (százalékpont)', baseline_mae_pp: 'Referencia MAE (százalékpont)',
}

export function useSavedAnalyses() {
  const records = ref<SavedListItem[]>([])
  const error = ref(''), busy = ref(false), loaded = ref(false), query = ref('')
  const history = ref<CompanyObservation[]>()
  const searchedCompany = ref('')
  async function refresh() {
    busy.value = true; error.value = ''
    try { records.value = (await request<{ analyses: SavedListItem[] }>('/api/analyses')).analyses }
    catch (e) { error.value = message(e) } finally { busy.value = false; loaded.value = true }
  }
  async function company(value = query.value) {
    value = value.trim()
    if (!value) return
    busy.value = true; error.value = ''; history.value = undefined
    searchedCompany.value = value; query.value = value
    try { history.value = (await request<{ rows: CompanyObservation[] }>('/api/company?company=' + encodeURIComponent(value))).rows }
    catch (e) { error.value = message(e) } finally { busy.value = false }
  }
  onMounted(refresh)
  return { records, error, busy, loaded, query, history, searchedCompany, refresh, company }
}

export function useSavedAnalysis(id: Ref<string>) {
  const selected = ref<SavedAnalysis>(), error = ref(''), busy = ref(false)
  async function open() {
    busy.value = true; error.value = ''; selected.value = undefined
    try { selected.value = await request<SavedAnalysis>('/api/analysis?id=' + encodeURIComponent(id.value)) }
    catch (e) { error.value = message(e) } finally { busy.value = false }
  }
  function template() {
    if (!selected.value) return
    const risk = selected.value.task === 'risk'
    download(csv([risk ? ['row', 'actual_class'] : ['row', 'target_year', 'actual_ratio'],
      ...selected.value.result.rows.map(row => risk ? [row.row, ''] : [row.row, row.target_year, ''])]), 'tenyadat_sablon.csv')
  }
  async function outcomes(file: File) {
    if (!selected.value || busy.value) return
    busy.value = true; error.value = ''
    try {
      if (file.size > 2_000_000) throw new Error('A fájl legfeljebb 2 MB lehet.')
      selected.value.evaluation = await request<Evaluation>('/api/outcomes?id=' + encodeURIComponent(selected.value.id), { method: 'POST', body: file })
      notify(`Visszamérés kész: ${selected.value.evaluation.matched} / ${selected.value.evaluation.total} rekord.`)
    } catch (e) { error.value = message(e) } finally { busy.value = false }
  }
  function exportSaved() {
    if (!selected.value) return
    const risk = selected.value.task === 'risk'
    const keys: (keyof ResultRow)[] = risk ? ['row', 'company_id', 'observation_date', 'score', 'flag', 'missing', 'outside'] : ['row', 'company_id', 'observation_date', 'target_year', 'baseline', 'prediction', 'change_pp', 'missing']
    download(csv([[...keys, 'model', 'model_created'], ...selected.value.result.rows.map(row => [...keys.map(k => row[k]), selected.value!.model, selected.value!.model_created])]), 'mentett_eredmenyek.csv')
  }
  const printReport = () => window.print()
  watch(id, open, { immediate: true })
  return { selected, error, busy, open, template, outcomes, exportSaved, printReport }
}
