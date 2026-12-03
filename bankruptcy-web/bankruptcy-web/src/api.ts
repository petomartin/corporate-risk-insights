const OFFLINE = 'Az API nem érhető el. Indítsd el a Python-szervert.'
export async function request<T>(url: string, options?: RequestInit): Promise<T> {
  let response: Response
  try { response = await fetch(url, options) }
  catch (cause) {
    if (cause instanceof DOMException && cause.name === 'AbortError') throw cause
    throw new Error(OFFLINE)
  }
  if (!response.headers.get('content-type')?.includes('application/json')) throw new Error(OFFLINE)
  const body = await response.json()
  if (!response.ok) throw new Error(body.error ?? 'A feldolgozás sikertelen.')
  return body as T
}
export const message = (cause: unknown) => cause instanceof Error ? cause.message : 'A feldolgozás sikertelen.'
