<script setup lang="ts">
import { Check } from '@lucide/vue'
import type { Item } from '@/api/types'
import PhotoThumb from '@/components/PhotoThumb.vue'
import { formatQuantity } from '@/composables/items'

defineProps<{ item: Item; busy: boolean; canPurchase: boolean }>()
defineEmits<{ toggle: []; open: [] }>()
</script>

<template>
  <li class="flex items-start gap-1">
    <button
      v-if="canPurchase"
      class="grid size-14 shrink-0 place-items-center"
      :disabled="busy"
      :aria-label="item.purchased_at ? `Devolver ${item.name} a la lista` : `Marcar ${item.name} como comprado`"
      @click="$emit('toggle')"
    >
      <span
        class="grid size-8 place-items-center rounded-full border-2 transition"
        :class="item.purchased_at || busy ? 'border-leaf bg-leaf text-white' : 'border-muted/50'"
      >
        <Check v-if="item.purchased_at || busy" class="size-5" stroke-width="3" aria-hidden="true" />
      </span>
    </button>
    <component
      :is="item.purchased_at ? 'div' : 'button'"
      class="min-h-14 min-w-0 flex-1 py-3 pr-4 text-left"
      :class="!canPurchase && 'pl-4'"
      @click="!item.purchased_at && $emit('open')"
    >
      <span class="flex items-baseline justify-between gap-3">
        <span
          class="min-w-0 leading-snug font-bold break-words"
          :class="item.purchased_at && 'text-muted line-through'"
        >
          {{ item.name }}
        </span>
        <span class="shrink-0 text-base font-bold" :class="item.purchased_at ? 'text-muted' : 'text-leaf-dark'">
          {{ formatQuantity(item.quantity, item.unit) }}
        </span>
      </span>
      <span v-if="item.note && !item.purchased_at" class="mt-0.5 block text-base break-words">{{ item.note }}</span>
      <span class="block text-base break-words text-muted">
        {{ item.purchased_by ? `Lo compró ${item.purchased_by.name}` : `Lo pidió ${item.added_by.name}` }}
      </span>
    </component>
    <PhotoThumb v-if="item.image_id" :id="item.image_id" :name="item.name" class="my-2 mr-3" />
  </li>
</template>
