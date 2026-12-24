<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { Minus, Plus, Trash2, X } from '@lucide/vue'
import { UNITS, type Category, type Item, type ItemData } from '@/api/types'
import CategoryIcon from '@/components/CategoryIcon.vue'
import ErrorNote from '@/components/ErrorNote.vue'
import PhotoField from '@/components/PhotoField.vue'
import { useAction } from '@/composables/action'
import { findDuplicate, formatQuantity, newId, parseQuantity } from '@/composables/items'

const props = defineProps<{
  /** Product being edited, or null to add one. */
  item: Item | null
  /** Values to start from when adding: an earlier purchase. */
  template?: Item
  items: Item[]
  categories: Category[]
  defaultCategory?: number | null
  canRemove?: boolean
  save: (id: string, data: ItemData) => Promise<void>
}>()
const emit = defineEmits<{ close: []; remove: [item: Item] }>()

const { busy, error, run } = useAction()
const dialog = ref<HTMLDialogElement>()
// Stays the same if saving fails and is retried, so the product is never added twice.
const id = props.item?.id ?? newId()
const start = props.item ?? props.template

const name = ref(start?.name ?? '')
const quantity = ref(String(start?.quantity ?? 1).replace('.', ','))
const unit = ref(start?.unit ?? 'unidad')
const note = ref(start?.note ?? '')
const categoryId = ref(start?.category_id ?? props.defaultCategory ?? null)
const imageId = ref(start?.image_id ?? null)
const uploading = ref(false)
const duplicate = computed(() => findDuplicate(props.items, name.value, id))

onMounted(() => dialog.value!.showModal())

function step(by: number) {
  const next = Math.round(((parseQuantity(quantity.value) ?? 0) + by) * 100) / 100
  if (next > 0 && next <= 9999) quantity.value = String(next).replace('.', ',')
}

function submit() {
  const amount = parseQuantity(quantity.value)
  if (!name.value.trim()) error.value = 'Escribe qué hace falta.'
  else if (amount === null) error.value = 'La cantidad no es válida. Ejemplo: 2 o 1,5.'
  else if (categoryId.value === null) error.value = 'Elige una categoría.'
  else {
    const data = {
      name: name.value,
      quantity: amount,
      unit: unit.value,
      note: note.value,
      category_id: categoryId.value,
      image_id: imageId.value,
    }
    run(async () => {
      await props.save(id, data)
      emit('close')
    })
  }
}
</script>

<template>
  <dialog
    ref="dialog"
    aria-labelledby="item-form-title"
    class="mx-auto mt-auto max-h-[92dvh] w-full max-w-lg overflow-y-auto overscroll-contain rounded-t-3xl bg-white text-ink backdrop:bg-ink/50 sm:mb-auto sm:rounded-3xl"
    @close="$emit('close')"
    @click.self="dialog!.close()"
  >
    <form class="grid gap-5 p-5 pb-0" novalidate @submit.prevent="submit">
      <header class="flex items-center justify-between">
        <h2 id="item-form-title" class="text-2xl font-extrabold">
          {{ item ? 'Editar producto' : template ? 'Pedir otra vez' : 'Agregar producto' }}
        </h2>
        <button type="button" class="-mr-2 grid size-11 place-items-center" aria-label="Cerrar" @click="dialog!.close()">
          <X />
        </button>
      </header>

      <div class="grid gap-1.5">
        <label for="item-name" class="font-bold">¿Qué hace falta?</label>
        <input
          id="item-name"
          v-model="name"
          class="field"
          maxlength="80"
          autocomplete="off"
          enterkeyhint="done"
          :autofocus="!start"
        />
        <p v-if="duplicate" class="rounded-2xl bg-amber-100 px-4 py-3 text-base text-amber-950">
          Ya está en la lista: {{ formatQuantity(duplicate.quantity, duplicate.unit) }}, lo pidió
          {{ duplicate.added_by.name }}.
        </p>
      </div>

      <div class="grid gap-1.5">
        <label for="item-quantity" class="font-bold">Cantidad</label>
        <div class="flex gap-2">
          <button type="button" class="btn btn-soft w-13 shrink-0 px-0" aria-label="Menos" @click="step(-1)">
            <Minus />
          </button>
          <input
            id="item-quantity"
            v-model="quantity"
            class="field px-1 text-center font-bold"
            inputmode="decimal"
            autocomplete="off"
          />
          <button type="button" class="btn btn-soft w-13 shrink-0 px-0" aria-label="Más" @click="step(1)">
            <Plus />
          </button>
          <select v-model="unit" class="field w-32 shrink-0 px-3" aria-label="Unidad">
            <option v-for="u in UNITS" :key="u">{{ u }}</option>
          </select>
        </div>
      </div>

      <fieldset>
        <legend class="mb-1.5 font-bold">Categoría</legend>
        <div class="grid grid-cols-2 gap-2">
          <label
            v-for="category in categories"
            :key="category.id"
            class="flex min-h-13 cursor-pointer items-center gap-2 rounded-2xl border-2 border-line px-2 text-base leading-tight font-bold has-checked:border-leaf has-checked:bg-leaf-soft has-focus-visible:outline-3 has-focus-visible:outline-leaf"
          >
            <input v-model="categoryId" type="radio" name="category" :value="category.id" class="sr-only" />
            <CategoryIcon :icon="category.icon" />
            {{ category.name }}
          </label>
        </div>
      </fieldset>

      <div class="grid gap-1.5">
        <label for="item-note" class="font-bold">
          Detalles <span class="font-normal text-muted">(opcional)</span>
        </label>
        <textarea
          id="item-note"
          v-model="note"
          class="field py-3"
          rows="2"
          maxlength="300"
          placeholder="Marca, tamaño, sabor…"
        />
      </div>

      <PhotoField v-model="imageId" @uploading="uploading = $event" />

      <div class="sticky bottom-0 -mx-5 grid gap-2 border-t border-line bg-white px-5 pt-3 pb-[max(1rem,env(safe-area-inset-bottom))]">
        <ErrorNote :message="error" />
        <div class="flex gap-2">
          <button
            v-if="item && canRemove"
            type="button"
            class="btn btn-danger"
            :disabled="busy"
            @click="$emit('remove', item)"
          >
            <Trash2 class="size-5" aria-hidden="true" /> Eliminar
          </button>
          <button class="btn btn-primary flex-1" :disabled="busy || uploading">
            {{ item ? 'Guardar' : duplicate ? 'Agregar igual' : 'Agregar' }}
          </button>
        </div>
      </div>
    </form>
  </dialog>
</template>
