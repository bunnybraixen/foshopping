import { ref } from 'vue'
import { ApiError } from '@/api/client'

/** Runs one user action at a time, exposing whether it is busy and what went wrong. */
export function useAction() {
  const busy = ref(false)
  const error = ref('')

  async function run(action: () => Promise<void>) {
    if (busy.value) return
    busy.value = true
    error.value = ''
    try {
      await action()
    } catch (e) {
      if (!(e instanceof ApiError)) console.error(e)
      error.value = e instanceof ApiError ? e.message : 'Algo salió mal. Prueba de nuevo.'
    } finally {
      busy.value = false
    }
  }

  return { busy, error, run }
}
