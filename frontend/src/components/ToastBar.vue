<script setup lang="ts">
import type { Toast } from '@/composables/toast'

const toast = defineModel<Toast | null>({ required: true })

function undo() {
  const action = toast.value?.undo
  toast.value = null
  action?.()
}
</script>

<template>
  <div
    class="pointer-events-none fixed inset-x-0 bottom-[calc(5rem+env(safe-area-inset-bottom))] mx-auto grid max-w-lg gap-3 px-4"
  >
    <slot />
    <div role="status">
      <div
        v-if="toast"
        class="pointer-events-auto flex min-h-13 items-center justify-between gap-3 rounded-2xl bg-ink py-1 pr-2 pl-4 text-white shadow-lg"
      >
        <span class="min-w-0 break-words">{{ toast.text }}</span>
        <button v-if="toast.undo" class="min-h-11 shrink-0 px-3 font-bold text-lime-200" @click="undo">
          Deshacer
        </button>
      </div>
    </div>
  </div>
</template>
