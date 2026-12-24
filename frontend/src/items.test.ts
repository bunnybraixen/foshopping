import { describe, expect, it } from 'vitest'
import type { Item } from '@/api/types'
import { findDuplicate, formatQuantity, newId, parseQuantity } from '@/composables/items'

const item = (id: string, name: string, purchased_at: string | null = null) =>
  ({ id, name, purchased_at }) as Item

describe('items', () => {
  it('creates valid and different ids', () => {
    expect(newId()).toMatch(/^[\da-f]{8}-[\da-f]{4}-4[\da-f]{3}-[89ab][\da-f]{3}-[\da-f]{12}$/)
    expect(newId()).not.toBe(newId())
  })

  it('finds pending duplicates ignoring case and accents', () => {
    const items = [item('1', 'Jabón'), item('2', 'Pan', '2026-01-01')]
    expect(findDuplicate(items, ' jabon ')?.id).toBe('1')
    expect(findDuplicate(items, 'jabón', '1')).toBeUndefined()
    expect(findDuplicate(items, 'pan')).toBeUndefined()
  })

  it('writes quantities the way people read them', () => {
    expect(formatQuantity(1, 'unidad')).toBe('1 unidad')
    expect(formatQuantity(3, 'caja')).toBe('3 cajas')
    expect(formatQuantity(1.5, 'kg')).toBe('1,5 kg')
  })

  it('understands comma and point', () => {
    expect(parseQuantity('1,5')).toBe(1.5)
    expect(parseQuantity(' 2.25 ')).toBe(2.25)
    for (const bad of ['', '0', '-1', '1,234', '10000', 'dos', '1e3']) expect(parseQuantity(bad)).toBeNull()
  })
})
