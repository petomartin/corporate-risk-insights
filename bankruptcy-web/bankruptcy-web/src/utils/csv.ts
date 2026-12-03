export function download(text: string, filename: string, mime = 'text/csv;charset=utf-8') {
  const url = URL.createObjectURL(new Blob(['\ufeff' + text], { type: mime }))
  const link = document.createElement('a')
  link.href = url; link.download = filename; link.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
export function csv(rows: unknown[][]) {
  return rows.map(row => row.map(value => {
    let text = String(value ?? '')
    if (typeof value === 'string' && /^[=+\-@\t\r\n]/.test(text)) text = "'" + text
    return '"' + text.replaceAll('"', '""') + '"'
  }).join(';')).join('\r\n')
}
