export type View = 'home' | 'risk' | 'cost' | 'models' | 'history' | 'analysis'

export interface Model {
  id: string
  task: 'risk' | 'cost'
  dataset: string
  model: string
  columns: string[]
  threshold?: number
  cutoff?: string
  created: string
  train_rows: number
  metrics: Record<string, number> | null
  versions: Record<string, string>
}
export interface ResultRow {
  row: number
  observation_date?: string | null
  company_id: string
  score?: number
  flag?: boolean
  missing: number
  outside?: number
  contributions?: { name: string; value: number }[]
  target_year?: number
  baseline?: number
  prediction?: number
  change_pp?: number
}
export interface Result {
  task: 'risk' | 'cost'
  model: string
  created: string
  threshold?: number
  rows: ResultRow[]
}
export interface Benchmark {
  risk: Record<string, string | number>[]
  cost: Record<string, string | number>[]
}
export interface Validation {
  ok: boolean; rows: number; columns: string[]; raw_columns: string[]
  preview: Record<string, string>[]; error_count: number; warning_count: number
  missing_cells: number; outside_cells: number; fingerprint?: string
  issues: { level: string; row: number | null; column: string | null; message: string }[]
  field_stats: { column: string; missing: number; invalid: number; outside: number }[]
}
export interface Evaluation {
  evaluated_at: string; matched: number; total: number; metrics: Record<string, number | null>
}
export interface SavedAnalysis {
  id: string; saved_at: string; model: string; model_created: string; task: 'risk' | 'cost'
  input_csv: string; mapping: Record<string, string>; result: Result; validation: Validation
  versions: Record<string, string>; identified: boolean; evaluation?: Evaluation
}
export interface SavedListItem {
  id: string; saved_at: string; model: string; task?: 'risk' | 'cost'; rows: number; evaluated: boolean
}
export interface Comparison { model: string; result?: Result; error?: string }
