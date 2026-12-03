import { ref } from 'vue'

export interface Toast { id: number; text: string; kind: 'success' | 'error' | 'info' }
export const toasts = ref<Toast[]>([])
let next = 0

export function notify(text: string, kind: Toast['kind'] = 'success', timeout = 4500) {
  const id = ++next
  toasts.value.push({ id, text, kind })
  setTimeout(() => dismiss(id), timeout)
}
export function dismiss(id: number) {
  toasts.value = toasts.value.filter(toast => toast.id !== id)
}
