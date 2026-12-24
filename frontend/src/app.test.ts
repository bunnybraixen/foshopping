import { afterEach, describe, expect, it, vi } from 'vitest'
import { api } from '@/api/client'
import { COLORS, nextColor } from '@/composables/colors'
import { redirectFor } from '@/router'

describe('redirectFor', () => {
  it('sends everyone to the wizard until the family exists', () => {
    expect(redirectFor('home', true, false)).toBe('setup')
    expect(redirectFor('setup', true, false)).toBeNull()
  })
  it('asks to sign in', () => {
    expect(redirectFor('profile', false, false)).toBe('login')
    expect(redirectFor('setup', false, false)).toBe('login')
    expect(redirectFor('login', false, false)).toBeNull()
  })
  it('keeps signed-in people away from sign-in and setup', () => {
    expect(redirectFor('login', false, true)).toBe('home')
    expect(redirectFor('setup', false, true)).toBe('home')
    expect(redirectFor('profile', false, true)).toBeNull()
  })
})

describe('nextColor', () => {
  it('prefers unused colors and repeats when all are taken', () => {
    const all = Object.keys(COLORS)
    expect(nextColor([])).toBe(all[0])
    expect(nextColor([all[0]!, all[2]!])).toBe(all[1])
    expect(all).toContain(nextColor([...all, ...all]))
  })
})

describe('api errors', () => {
  afterEach(() => vi.unstubAllGlobals())
  const reply = (status: number, body: unknown) =>
    vi.stubGlobal('fetch', async () => new Response(JSON.stringify(body), { status }))

  it('shows the message from the server', async () => {
    reply(409, { detail: 'Ya hay alguien con ese nombre.' })
    await expect(api('POST', '/members')).rejects.toThrow('Ya hay alguien con ese nombre.')
  })
  it('hides technical validation details', async () => {
    reply(422, { detail: [{ loc: ['body'] }] })
    await expect(api('POST', '/members')).rejects.toThrow('Revisa los datos.')
  })
  it('explains a lost connection', async () => {
    vi.stubGlobal('fetch', async () => Promise.reject(new TypeError()))
    await expect(api('GET', '/status')).rejects.toThrow('wifi')
  })
})
