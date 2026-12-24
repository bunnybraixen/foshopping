import { api, ApiError } from '@/api/client'

const MAX_SIDE = 1280

export const photoUrl = (id: string) => `/api/images/${id}`

/** Shrinks a photo on the phone, so a 10 MB picture uploads in an instant. */
async function shrink(file: File): Promise<Blob> {
  const url = URL.createObjectURL(file)
  try {
    const image = new Image()
    image.src = url
    await image.decode()
    const scale = Math.min(1, MAX_SIDE / Math.max(image.naturalWidth, image.naturalHeight))
    const canvas = document.createElement('canvas')
    canvas.width = Math.max(1, Math.round(image.naturalWidth * scale))
    canvas.height = Math.max(1, Math.round(image.naturalHeight * scale))
    const context = canvas.getContext('2d')!
    context.fillStyle = 'white'
    context.fillRect(0, 0, canvas.width, canvas.height)
    context.drawImage(image, 0, 0, canvas.width, canvas.height)
    return await new Promise((resolve, reject) =>
      canvas.toBlob((blob) => (blob ? resolve(blob) : reject(new Error('toBlob'))), 'image/jpeg', 0.85),
    )
  } catch {
    throw new ApiError(0, 'No se pudo leer esa foto. Prueba con otra.')
  } finally {
    URL.revokeObjectURL(url)
  }
}

/** Returns the id of the stored photo. */
export async function uploadPhoto(file: File): Promise<string> {
  return (await api<{ id: string }>('POST', '/images', await shrink(file))).id
}
