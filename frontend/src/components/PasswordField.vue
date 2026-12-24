<script setup lang="ts">
import { ref, useId } from 'vue'
import { Eye, EyeOff } from '@lucide/vue'
import { MIN_PASSWORD } from '@/api/types'

defineProps<{ label: string; isNew?: boolean }>()
const model = defineModel<string>({ required: true })
const visible = ref(false)
const id = useId()
</script>

<template>
  <div class="grid gap-1.5">
    <label :for="id" class="font-bold">{{ label }}</label>
    <div class="relative">
      <input
        :id="id"
        v-model="model"
        class="field pr-14"
        :type="visible ? 'text' : 'password'"
        :autocomplete="isNew ? 'new-password' : 'current-password'"
        :minlength="isNew ? MIN_PASSWORD : undefined"
        maxlength="128"
        autocapitalize="none"
        required
      />
      <button
        type="button"
        class="absolute inset-y-0 right-0 grid w-13 place-items-center text-muted"
        :aria-label="visible ? 'Ocultar contraseña' : 'Mostrar contraseña'"
        @click="visible = !visible"
      >
        <component :is="visible ? EyeOff : Eye" class="size-6" />
      </button>
    </div>
    <p v-if="isNew" class="text-base text-muted">Mínimo {{ MIN_PASSWORD }} caracteres.</p>
  </div>
</template>
