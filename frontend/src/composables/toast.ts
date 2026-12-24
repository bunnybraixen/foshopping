import { onUnmounted, ref } from 'vue'

export interface Toast {
  text: string
  undo?: () => unknown
}

export function useToast() {
  const toast = ref<Toast | null>(null)
  let timer = 0
  onUnmounted(() => clearTimeout(timer))

  function showToast(text: string, undo?: Toast['undo']) {
    clearTimeout(timer)
    toast.value = { text, undo }
    timer = window.setTimeout(() => (toast.value = null), 6000)
  }

  return { toast, showToast }
}
