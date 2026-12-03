export const modelName = (name: string) => ({
  logistic: 'Logisztikus regresszió',
  lightgbm: 'LightGBM',
  ebm: 'EBM',
  xgboost: 'XGBoost',
  ridge: 'Ridge',
  dummy: 'Konstans referencia',
  persistence: 'Előző évi arány',
}[name] ?? name)
export const datasetName = (name: string) => ({ polish_1y: 'Lengyel · 1 éves', taiwanese: 'Tajvani', cost: 'Költségarány' }[name] ?? name)
export const format = (value: number | undefined, digits = 3) =>
  value == null ? '—' : value.toLocaleString('hu-HU', { maximumFractionDigits: digits, minimumFractionDigits: digits })

export const fmt = (value: number | undefined | null, digits = 3) => value == null ? '—'
  : value.toLocaleString('hu-HU', { maximumFractionDigits: digits })

export const taskName = (task: string | undefined) => task === 'cost' ? 'Költségarány' : 'Csődkockázat'
export const dateTime = (value: string | undefined | null) =>
  value ? new Date(value).toLocaleString('hu-HU', { dateStyle: 'medium', timeStyle: 'short' }) : '—'
export const dateOnly = (value: string | undefined | null) =>
  value ? new Date(value).toLocaleDateString('hu-HU', { dateStyle: 'medium' }) : '—'
export const fileSize = (bytes: number) =>
  bytes < 1024 ? `${bytes} B` : `${(bytes / 1024).toLocaleString('hu-HU', { maximumFractionDigits: 1 })} KB`

export function modelLabel(id: string) {
  const index = id.lastIndexOf('-')
  if (index < 0) return id
  return `${datasetName(id.slice(0, index))} · ${modelName(id.slice(index + 1))}`
}
