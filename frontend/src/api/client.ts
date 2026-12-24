export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message)
  }
}

let onSessionEnded = () => {}

/** Registers what to do when the server says nobody is signed in on this device. */
export function whenSessionEnds(callback: () => void) {
  onSessionEnded = callback
}

/** Calls the backend; a Blob body is sent as it is. Every failure becomes an ApiError with a message ready to show. */
export async function api<T = void>(method: string, path: string, body?: unknown): Promise<T> {
  const isFile = body instanceof Blob
  let response: Response
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers: body === undefined ? {} : { 'Content-Type': isFile ? body.type : 'application/json' },
      body: body === undefined || isFile ? body : JSON.stringify(body),
    })
  } catch {
    throw new ApiError(0, 'No hay conexión. ¿Estás en el wifi de la casa?')
  }
  if (response.status === 204) return undefined as T
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    if (response.status === 401) onSessionEnded()
    // Validation errors come as a list of technical details, not as text for people.
    const detail = typeof data?.detail === 'string' ? data.detail : null
    const fallback = response.status === 422 ? 'Revisa los datos.' : 'Algo salió mal. Prueba de nuevo.'
    throw new ApiError(response.status, detail ?? fallback)
  }
  return data as T
}
