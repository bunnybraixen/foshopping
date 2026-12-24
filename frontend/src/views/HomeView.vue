<script setup lang="ts">
import { computed, onUnmounted, ref } from 'vue'
import { Plus, ShoppingBasket } from '@lucide/vue'
import { ApiError } from '@/api/client'
import type { Item } from '@/api/types'
import CategoryIcon from '@/components/CategoryIcon.vue'
import ErrorNote from '@/components/ErrorNote.vue'
import ItemForm from '@/components/ItemForm.vue'
import ItemRow from '@/components/ItemRow.vue'
import { useItems } from '@/composables/items'
import { useSession } from '@/composables/session'

const { me } = useSession()
const isAdmin = computed(() => me.value?.is_admin ?? false)
const list = useItems()
const { items, categories, loaded, offline, pending, purchased } = list

const filter = ref<number | null>(null)
const editing = ref<Item | 'new' | null>(null)
/** Items being marked: several can be tapped in a row without waiting. */
const busy = ref(new Set<string>())

const matches = (item: Item) => filter.value === null || item.category_id === filter.value
const groups = computed(() =>
  categories.value
    .map((category) => ({ category, items: pending.value.filter((i) => i.category_id === category.id) }))
    .filter((group) => group.items.length),
)
const visibleGroups = computed(() =>
  groups.value.filter((g) => filter.value === null || g.category.id === filter.value),
)
const visiblePurchased = computed(() => purchased.value.filter(matches))
/** Keeps the chosen filter visible even after its last product is bought. */
const chips = computed(() =>
  categories.value.filter((c) => c.id === filter.value || groups.value.some((g) => g.category.id === c.id)),
)

const toast = ref<{ text: string; undo?: () => Promise<void> } | null>(null)
let toastTimer = 0
function showToast(text: string, undo?: () => Promise<void>) {
  clearTimeout(toastTimer)
  toast.value = { text, undo }
  toastTimer = window.setTimeout(() => (toast.value = null), 6000)
}
onUnmounted(() => clearTimeout(toastTimer))

async function attempt(id: string, action: () => Promise<void>) {
  if (busy.value.has(id)) return
  busy.value.add(id)
  try {
    await action()
  } catch (e) {
    showToast(e instanceof ApiError ? e.message : 'Algo salió mal. Prueba de nuevo.')
  } finally {
    busy.value.delete(id)
  }
}

const toggle = (item: Item) =>
  attempt(item.id, async () => {
    if (item.purchased_at) return list.undoPurchase(item.id)
    await list.purchase(item.id)
    showToast(`${item.name}: comprado`, () => attempt(item.id, () => list.undoPurchase(item.id)))
  })

function remove(item: Item) {
  editing.value = null
  attempt(item.id, async () => {
    await list.remove(item.id)
    showToast(`${item.name}: eliminado`, () => attempt(item.id, () => list.restore(item.id)))
  })
}

function undo() {
  const action = toast.value?.undo
  toast.value = null
  action?.()
}
</script>

<template>
  <header>
    <h1 class="text-3xl font-extrabold">Lista de compras</h1>
    <p v-if="loaded" class="mt-1 text-muted">
      {{
        pending.length === 0
          ? 'No falta nada'
          : pending.length === 1
            ? 'Falta 1 producto'
            : `Faltan ${pending.length} productos`
      }}
    </p>
  </header>
  <ErrorNote :message="offline" class="mt-4" />

  <div
    v-if="chips.length > 1 || filter !== null"
    class="-mx-4 mt-4 flex gap-2 overflow-x-auto px-4 py-1 [scrollbar-width:none]"
    role="group"
    aria-label="Filtrar por categoría"
  >
    <button
      v-for="chip in [{ id: null, name: 'Todo' }, ...chips]"
      :key="chip.id ?? 0"
      class="min-h-11 shrink-0 rounded-full px-4 text-base font-bold"
      :class="filter === chip.id ? 'bg-leaf text-white' : 'bg-white text-ink'"
      :aria-pressed="filter === chip.id"
      @click="filter = chip.id"
    >
      {{ chip.name }}
    </button>
  </div>

  <div class="mt-5 grid gap-5 pb-20">
    <section
      v-if="loaded && !visibleGroups.length"
      class="card grid justify-items-center gap-3 py-10 text-center"
    >
      <ShoppingBasket class="size-14 text-leaf" aria-hidden="true" />
      <h2 class="text-xl font-extrabold">{{ filter === null ? 'Todo comprado' : 'Nada pendiente aquí' }}</h2>
      <p class="text-muted">Cuando falte algo en casa, toca “Agregar”.</p>
    </section>

    <section v-for="group in visibleGroups" :key="group.category.id">
      <h2 class="mb-2 flex items-center gap-2 text-xl font-extrabold">
        <CategoryIcon :icon="group.category.icon" /> {{ group.category.name }}
      </h2>
      <ul class="card divide-y divide-line p-0">
        <ItemRow
          v-for="item in group.items"
          :key="item.id"
          :item="item"
          :busy="busy.has(item.id)"
          :can-purchase="isAdmin"
          @toggle="toggle(item)"
          @open="editing = item"
        />
      </ul>
    </section>

    <section v-if="visiblePurchased.length">
      <h2 class="mb-2 text-xl font-extrabold">Comprado hace poco</h2>
      <ul class="card divide-y divide-line p-0">
        <ItemRow
          v-for="item in visiblePurchased"
          :key="item.id"
          :item="item"
          :busy="busy.has(item.id)"
          :can-purchase="isAdmin"
          @toggle="toggle(item)"
        />
      </ul>
    </section>
  </div>

  <div
    class="pointer-events-none fixed inset-x-0 bottom-[calc(5rem+env(safe-area-inset-bottom))] mx-auto grid max-w-lg gap-3 px-4"
  >
    <button
      v-if="loaded"
      class="btn btn-primary pointer-events-auto justify-self-end shadow-lg"
      @click="editing = 'new'"
    >
      <Plus aria-hidden="true" /> Agregar
    </button>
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

  <ItemForm
    v-if="editing"
    :item="editing === 'new' ? null : editing"
    :items="items"
    :categories="categories"
    :default-category="filter"
    :can-remove="editing !== 'new' && (isAdmin || editing.added_by.id === me?.id)"
    :save="editing === 'new' ? list.add : list.edit"
    @close="editing = null"
    @remove="remove"
  />
</template>
