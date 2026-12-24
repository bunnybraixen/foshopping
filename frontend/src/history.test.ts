import { describe, expect, it } from 'vitest'
import type { Item } from '@/api/types'
import { groupByDay, HISTORY_PAGE, mergeFirstPage } from '@/composables/history'

const bought = (id: string, date: Date) => ({ id, purchased_at: date.toISOString() }) as Item

describe('history', () => {
  it('groups by day', () => {
    const today = new Date(2026, 0, 2, 12)
    const groups = groupByDay(
      [
        bought('a', new Date(2026, 0, 2, 9)),
        bought('b', new Date(2026, 0, 2, 0, 5)),
        bought('c', new Date(2026, 0, 1, 23, 55)),
        bought('d', new Date(2025, 11, 30)),
      ],
      today,
    )
    expect(groups.map((g) => [g.day, g.items.map((i) => i.id).join('')])).toEqual([
      ['Hoy', 'ab'],
      ['Ayer', 'c'],
      ['Martes, 30 de diciembre de 2025', 'd'],
    ])
  })

  it('keeps older pages when the first one is refreshed', () => {
    const page = Array.from({ length: HISTORY_PAGE }, (_, i) => bought(`n${i}`, new Date(2026, 1, 1, 0, 100 - i)))
    const old = bought('old', new Date(2025, 0, 1))
    expect(mergeFirstPage(page, [page[3]!, old])).toEqual([...page, old])
    expect(mergeFirstPage([page[0]!], [page[0]!, old])).toEqual([page[0]])
  })
})
