import type { Result } from '../types'
import { csv, download } from './csv'

export function exportResults(result: Result | undefined) {
  if (!result) return
  const risk = result.task === 'risk'
  const header = risk
    ? ['row', 'company_id', 'score', 'flag', 'missing', 'outside', 'threshold', 'model', 'model_created']
    : ['row', 'company_id', 'target_year', 'baseline', 'prediction', 'change_pp', 'missing', 'model', 'model_created']
  const rows = result.rows.map(row => risk
    ? [row.row, row.company_id, row.score, Number(row.flag), row.missing, row.outside,
      result.threshold, result.model, result.created]
    : [row.row, row.company_id, row.target_year, row.baseline, row.prediction, row.change_pp,
      row.missing, result.model, result.created])
  download(csv([header, ...rows]), 'ertekeles.csv')
}
