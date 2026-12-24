<script setup lang="ts">
import { ref } from 'vue'
import { Camera, X } from '@lucide/vue'
import ErrorNote from '@/components/ErrorNote.vue'
import { useAction } from '@/composables/action'
import { photoUrl, uploadPhoto } from '@/composables/photo'

const model = defineModel<string | null>({ required: true })
const emit = defineEmits<{ uploading: [busy: boolean] }>()
const { busy, error, run } = useAction()
const input = ref<HTMLInputElement>()

async function choose() {
  const file = input.value!.files?.[0]
  if (!file) return
  emit('uploading', true)
  await run(async () => {
    model.value = await uploadPhoto(file)
  })
  emit('uploading', false)
  // Choosing the same file again must work.
  if (input.value) input.value.value = ''
}
</script>

<template>
  <div class="grid gap-1.5">
    <p class="font-bold">Foto <span class="font-normal text-muted">(opcional)</span></p>
    <input
      ref="input"
      type="file"
      accept="image/*"
      class="hidden"
      aria-label="Elegir foto"
      @change="choose"
    />
    <div class="flex items-center gap-3">
      <img v-if="model" :src="photoUrl(model)" alt="Foto elegida" class="size-20 rounded-2xl bg-canvas object-cover" />
      <button type="button" class="btn btn-soft flex-1" :disabled="busy" @click="input!.click()">
        <Camera class="size-5" aria-hidden="true" />
        {{ busy ? 'Subiendo…' : model ? 'Cambiar foto' : 'Agregar foto' }}
      </button>
      <button
        v-if="model"
        type="button"
        class="btn btn-soft w-13 shrink-0 px-0"
        aria-label="Quitar foto"
        :disabled="busy"
        @click="model = null"
      >
        <X />
      </button>
    </div>
    <ErrorNote :message="error" />
  </div>
</template>
