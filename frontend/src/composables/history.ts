import { ref, watch } from 'vue'
import { api, ApiError } from '@/api/client'
import type { Item } from '@/api/types'
import { onServerChange } from '@/composables/live'

/** Must match HISTORY_PAGE in backend/app/routers/items.py. */
export const HISTORY_PAGE = 50

/** Puts a fresh first page in front of the older purchases already loaded. */
export function mergeFirstPage(fresh: Item[], loaded: Item[]): Item[] {
  const last = fresh[fresh.length - 1]?.purchased_at
  if (fresh.length < HISTORY_PAGE || !last) return fresh
  return [...fresh, ...loaded.filter((i) => i.purchased_at! < last)]
}

/** Groups purchases, already sorted, by the day they happened on this phone's calendar. */
export function groupByDay(items: Item[], today = new Date()): { day: string; items: Item[] }[] {
  const yesterday = new Date(today)
  yesterday.setDate(today.getDate() - 1)
  const title = (date: Date) => {
    if (date.toDateString() === today.toDateString()) return 'Hoy'
    if (date.toDateString() === yesterday.toDateString()) return 'Ayer'
    const year = date.getFullYear() === today.getFullYear() ? undefined : 'numeric'
    const text = date.toLocaleDateString('es', { weekday: 'long', day: 'numeric', month: 'long', year })
    return text.charAt(0).toUpperCase() + text.slice(1)
  }
  const groups: { day: string; items: Item[] }[] = []
  for (const item of items) {
    const day = title(new Date(item.purchased_at!))
    const current = groups[groups.length - 1]
    if (current?.day === day) current.items.push(item)
    else groups.push({ day, items: [item] })
  }
  return groups
}

export function useHistory() {
  const purchases = ref<Item[]>([])
  const search = ref('')
  const hasMore = ref(false)
  const loaded = ref(false)
  const problem = ref('')
  const loadingMore = ref(false)
  let latest = 0

  const fetchPage = (before?: string) => {
    const params = new URLSearchParams({ search: search.value.trim() })
    if (before) params.set('before', before)
    return api<Item[]>('GET', `/history?${params}`)
  }

  async function refresh(keepOlder: boolean) {
    const request = ++latest
    try {
      const fresh = await fetchPage()
      if (request !== latest) return
      const merged = keepOlder ? mergeFirstPage(fresh, purchases.value) : fresh
      if (merged.length === fresh.length) hasMore.value = fresh.length === HISTORY_PAGE
      purchases.value = merged
      loaded.value = true
      problem.value = ''
    } catch (e) {
      if (request === latest) problem.value = e instanceof ApiError ? e.message : 'Algo salió mal.'
    }
  }

  async function loadMore() {
    const last = purchases.value[purchases.value.length - 1]
    if (!last || loadingMore.value) return
    loadingMore.value = true
    const request = latest
    try {
      const older = await fetchPage(last.purchased_at!)
      // The search changed or the list was refreshed: the button is still there to try again.
      if (request !== latest) return
      purchases.value = [...purchases.value, ...older]
      hasMore.value = older.length === HISTORY_PAGE
    } catch (e) {
      problem.value = e instanceof ApiError ? e.message : 'Algo salió mal.'
    } finally {
      loadingMore.value = false
    }
  }

  let typing = 0
  watch(search, () => {
    clearTimeout(typing)
    typing = window.setTimeout(() => refresh(false), 250)
  })
  onServerChange(() => refresh(true))
  refresh(false)

  return { purchases, search, hasMore, loaded, problem, loadingMore, loadMore }
}
