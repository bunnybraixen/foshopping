<script setup lang="ts">
import { computed, ref } from 'vue'
import { Check, History, RotateCcw, Search } from '@lucide/vue'
import { ApiError } from '@/api/client'
import type { Item, ItemData } from '@/api/types'
import ErrorNote from '@/components/ErrorNote.vue'
import ItemForm from '@/components/ItemForm.vue'
import PhotoThumb from '@/components/PhotoThumb.vue'
import ToastBar from '@/components/ToastBar.vue'
import { groupByDay, useHistory } from '@/composables/history'
import { findDuplicate, formatQuantity, newId, useItems } from '@/composables/items'
import { useToast } from '@/composables/toast'

const { purchases, search, hasMore, loaded, problem, loadingMore, loadMore } = useHistory()
const list = useItems()
const { items, categories, pending } = list
const { toast, showToast } = useToast()

const days = computed(() => groupByDay(purchases.value))
const again = ref<Item | null>(null)
const busy = ref(false)

const isPending = (item: Item) => findDuplicate(pending.value, item.name) !== undefined

async function add(id: string, data: ItemData) {
  await list.add(id, data)
  showToast(`${data.name.trim()}: en la lista`, () => attempt(() => list.remove(id)))
}

async function attempt(action: () => Promise<void>) {
  if (busy.value) return
  busy.value = true
  try {
    await action()
  } catch (e) {
    showToast(e instanceof ApiError ? e.message : 'Algo salió mal. Prueba de nuevo.')
  } finally {
    busy.value = false
  }
}

const askAgain = ({ name, quantity, unit, note, category_id, image_id }: Item) =>
  attempt(() => add(newId(), { name, quantity, unit, note, category_id, image_id }))
</script>

<template>
  <h1 class="text-3xl font-extrabold">Historial</h1>
  <p class="mt-1 text-muted">Toca “Pedir” cuando algo se acabe, o el nombre para cambiar la cantidad.</p>

  <div class="relative mt-4">
    <Search class="pointer-events-none absolute top-3.5 left-4 text-muted" aria-hidden="true" />
    <input
      v-model="search"
      type="search"
      class="field pl-13"
      placeholder="Buscar producto"
      aria-label="Buscar en el historial"
      maxlength="80"
      autocomplete="off"
    />
  </div>
  <ErrorNote :message="problem" class="mt-4" />

  <div class="mt-5 grid gap-5 pb-20">
    <section v-if="loaded && !purchases.length" class="card grid justify-items-center gap-3 py-10 text-center">
      <History class="size-14 text-leaf" aria-hidden="true" />
      <h2 class="text-xl font-extrabold">{{ search.trim() ? 'Sin resultados' : 'Aún no hay compras' }}</h2>
      <p class="text-muted">
        {{ search.trim() ? 'Prueba con otra palabra.' : 'Aquí aparecerá todo lo que se vaya comprando.' }}
      </p>
    </section>

    <section v-for="group in days" :key="group.day">
      <h2 class="mb-2 text-xl font-extrabold">{{ group.day }}</h2>
      <ul class="card divide-y divide-line p-0">
        <li v-for="item in group.items" :key="item.id" class="flex items-center gap-3 py-2 pr-3 pl-4">
          <PhotoThumb v-if="item.image_id" :id="item.image_id" :name="item.name" />
          <button class="min-h-14 min-w-0 flex-1 text-left" @click="again = item">
            <span class="block leading-snug font-bold break-words">{{ item.name }}</span>
            <span class="block text-base break-words text-muted">
              {{ formatQuantity(item.quantity, item.unit) }} · {{ item.purchased_by?.name }}
            </span>
          </button>
          <span
            v-if="isPending(item)"
            class="flex min-h-11 shrink-0 items-center gap-1.5 px-2 text-base font-bold text-leaf-dark"
          >
            <Check class="size-5" aria-hidden="true" /> En la lista
          </span>
          <button
            v-else
            class="btn btn-soft min-h-11 shrink-0 px-4 text-base"
            :disabled="busy"
            :aria-label="`Pedir ${item.name} otra vez`"
            @click="askAgain(item)"
          >
            <RotateCcw class="size-4.5" aria-hidden="true" /> Pedir
          </button>
        </li>
      </ul>
    </section>
    <button v-if="hasMore" class="btn btn-soft" :disabled="loadingMore" @click="loadMore">
      Ver compras anteriores
    </button>
  </div>

  <ToastBar v-model="toast" />
  <ItemForm
    v-if="again"
    :item="null"
    :template="again"
    :items="items"
    :categories="categories"
    :save="add"
    @close="again = null"
  />
</template>
