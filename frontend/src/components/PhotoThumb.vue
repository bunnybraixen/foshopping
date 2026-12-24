<script setup lang="ts">
import { nextTick, ref } from 'vue'
import { X } from '@lucide/vue'
import { photoUrl } from '@/composables/photo'

defineProps<{ id: string; name: string }>()
const open = ref(false)
const dialog = ref<HTMLDialogElement>()

async function show() {
  open.value = true
  await nextTick()
  dialog.value!.showModal()
}
</script>

<template>
  <button type="button" class="block shrink-0" :aria-label="`Ver foto de ${name}`" @click="show">
    <img :src="photoUrl(id)" alt="" loading="lazy" class="size-14 rounded-xl bg-canvas object-cover" />
  </button>
  <dialog
    v-if="open"
    ref="dialog"
    :aria-label="`Foto de ${name}`"
    class="m-auto max-h-none max-w-none bg-transparent p-0 text-white backdrop:bg-ink/90"
    @close="open = false"
    @click="dialog!.close()"
  >
    <p class="mb-3 flex w-[92vw] max-w-lg items-center justify-between gap-3 text-xl font-bold">
      <span class="min-w-0 break-words">{{ name }}</span>
      <button class="grid size-11 shrink-0 place-items-center" aria-label="Cerrar foto"><X /></button>
    </p>
    <img
      :src="photoUrl(id)"
      :alt="`Foto de ${name}`"
      class="max-h-[78dvh] w-[92vw] max-w-lg rounded-2xl object-contain"
    />
  </dialog>
</template>
