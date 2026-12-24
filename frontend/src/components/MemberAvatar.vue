<script setup lang="ts">
import { COLORS } from '@/composables/colors'

defineProps<{ name: string; color: string; large?: boolean }>()
</script>

<template>
  <span
    class="grid shrink-0 place-items-center rounded-full font-extrabold"
    :class="[COLORS[color], large ? 'size-18 text-3xl' : 'size-11 text-xl']"
    aria-hidden="true"
  >
    {{ Array.from(name.trim())[0]?.toUpperCase() }}
  </span>
</template>
