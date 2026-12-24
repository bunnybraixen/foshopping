<script lang="ts">
import { Apple, CupSoda, House, Package, PawPrint, Pill, ShowerHead, SprayCan } from '@lucide/vue'

/** Keys come from the `icon` column of the categories table. */
const LOOKS = {
  food: { icon: Apple, colors: 'bg-red-100 text-red-800' },
  drinks: { icon: CupSoda, colors: 'bg-orange-100 text-orange-800' },
  cleaning: { icon: SprayCan, colors: 'bg-cyan-100 text-cyan-800' },
  hygiene: { icon: ShowerHead, colors: 'bg-violet-100 text-violet-800' },
  pets: { icon: PawPrint, colors: 'bg-amber-100 text-amber-800' },
  pharmacy: { icon: Pill, colors: 'bg-pink-100 text-pink-800' },
  home: { icon: House, colors: 'bg-emerald-100 text-emerald-800' },
  other: { icon: Package, colors: 'bg-slate-200 text-slate-700' },
}
</script>

<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{ icon: string }>()
const look = computed(() => LOOKS[props.icon as keyof typeof LOOKS] ?? LOOKS.other)
</script>

<template>
  <span class="grid size-9 shrink-0 place-items-center rounded-xl" :class="look.colors" aria-hidden="true">
    <component :is="look.icon" class="size-5" />
  </span>
</template>
