import { onUnmounted } from 'vue'

/** One connection per device over which the server says "something changed". */
const listeners = new Set<() => void>()
const SAFETY_REFRESH_MS = 60_000
const RETRY_MS = 5_000

let source: EventSource | null = null
let retry = 0
let safety = 0

const notify = () => listeners.forEach((listener) => listener())

function connect() {
  source?.close()
  clearTimeout(retry)
  source = new EventSource('/api/events')
  // Also after reconnecting: something may have changed in between.
  source.onopen = notify
  source.onmessage = notify
  source.onerror = () => {
    // The browser retries network failures by itself, but gives up on error answers.
    if (source?.readyState === EventSource.CLOSED) retry = window.setTimeout(connect, RETRY_MS)
  }
}

function onVisibility() {
  // Phones silently cut connections while locked, so start a new one.
  if (document.visibilityState === 'visible') connect()
}

export function startLive() {
  if (source) return
  connect()
  document.addEventListener('visibilitychange', onVisibility)
  safety = window.setInterval(() => document.visibilityState === 'visible' && notify(), SAFETY_REFRESH_MS)
}

export function stopLive() {
  source?.close()
  source = null
  clearTimeout(retry)
  clearInterval(safety)
  document.removeEventListener('visibilitychange', onVisibility)
}

/** Calls `listener` whenever the server data may have changed, while the component exists. */
export function onServerChange(listener: () => void) {
  listeners.add(listener)
  onUnmounted(() => listeners.delete(listener))
}
