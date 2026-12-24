import { computed, onUnmounted, ref } from 'vue'
import { api, ApiError } from '@/api/client'
import type { Category, Item, ItemData } from '@/api/types'

/** Random UUID. `crypto.randomUUID` does not exist on plain HTTP pages, `getRandomValues` does. */
export function newId(): string {
  const bytes = crypto.getRandomValues(new Uint8Array(16))
  bytes[6] = (bytes[6]! & 0x0f) | 0x40
  bytes[8] = (bytes[8]! & 0x3f) | 0x80
  const hex = Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('')
  return hex.replace(/^(.{8})(.{4})(.{4})(.{4})(.{12})$/, '$1-$2-$3-$4-$5')
}

const normalize = (text: string) =>
  text.trim().toLowerCase().normalize('NFD').replace(/\p{Diacritic}/gu, '')

/** A pending item with the same name, ignoring case and accents. */
export function findDuplicate(items: Item[], name: string, exceptId?: string): Item | undefined {
  const wanted = normalize(name)
  return items.find((i) => !i.purchased_at && i.id !== exceptId && normalize(i.name) === wanted)
}

const PLURALS: Record<string, string> = {
  unidad: 'unidades',
  paquete: 'paquetes',
  caja: 'cajas',
  docena: 'docenas',
}

export function formatQuantity(quantity: number, unit: string): string {
  const number = quantity.toLocaleString('es', { maximumFractionDigits: 2 })
  return `${number} ${quantity === 1 ? unit : (PLURALS[unit] ?? unit)}`
}

/** Accepts "1,5" and "1.5". Returns null when it is not a valid quantity. */
export function parseQuantity(text: string): number | null {
  if (!/^\d+([.,]\d{1,2})?$/.test(text.trim())) return null
  const value = Number(text.trim().replace(',', '.'))
  return value > 0 && value <= 9999 ? value : null
}

const REFRESH_MS = 5000

/** The shared list, kept up to date while the screen using it is open. */
export function useItems() {
  const items = ref<Item[]>([])
  const categories = ref<Category[]>([])
  const loaded = ref(false)
  const offline = ref('')
  let latest = 0

  async function refresh() {
    const request = ++latest
    try {
      if (!categories.value.length) categories.value = await api<Category[]>('GET', '/categories')
      const fresh = await api<Item[]>('GET', '/items')
      // A slow old answer must not overwrite a newer one.
      if (request !== latest) return
      items.value = fresh
      loaded.value = true
      offline.value = ''
    } catch (e) {
      if (request === latest) offline.value = e instanceof ApiError ? e.message : 'Algo salió mal.'
    }
  }

  // Polling until stage 4 brings live updates from the server.
  const refreshIfVisible = () => {
    if (document.visibilityState === 'visible') refresh()
  }
  const timer = setInterval(refreshIfVisible, REFRESH_MS)
  document.addEventListener('visibilitychange', refreshIfVisible)
  onUnmounted(() => {
    clearInterval(timer)
    document.removeEventListener('visibilitychange', refreshIfVisible)
  })
  refresh()

  /** Runs a change and reloads, also when it fails: someone else may have changed the item. */
  async function change(method: string, path: string, body?: object) {
    try {
      await api<unknown>(method, `/items${path}`, body)
    } finally {
      await refresh()
    }
  }

  return {
    items,
    categories,
    loaded,
    offline,
    refresh,
    pending: computed(() => items.value.filter((i) => !i.purchased_at)),
    purchased: computed(() =>
      items.value
        .filter((i) => i.purchased_at)
        .sort((a, b) => b.purchased_at!.localeCompare(a.purchased_at!)),
    ),
    add: (id: string, data: ItemData) => change('POST', '', { id, ...data }),
    edit: (id: string, data: ItemData) => change('PUT', `/${id}`, data),
    remove: (id: string) => change('DELETE', `/${id}`),
    restore: (id: string) => change('POST', `/${id}/restore`),
    purchase: (id: string) => change('PUT', `/${id}/purchase`),
    undoPurchase: (id: string) => change('DELETE', `/${id}/purchase`),
  }
}
