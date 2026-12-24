export interface Member {
  id: number
  name: string
  color: string
  is_admin: boolean
  has_password: boolean
}

export interface Status {
  setup_required: boolean
  me: Member | null
}

export interface Category {
  id: number
  name: string
  icon: string
}

/** Must match the `Unit` type in backend/app/schemas.py. */
export const UNITS = ['unidad', 'paquete', 'caja', 'docena', 'kg', 'g', 'L', 'ml'] as const

export interface ItemData {
  name: string
  quantity: number
  unit: string
  note: string | null
  category_id: number
  image_id: string | null
}

export interface Item extends ItemData {
  id: string
  added_by: { id: number; name: string; color: string }
  added_at: string
  purchased_by: { id: number; name: string; color: string } | null
  purchased_at: string | null
}

export const MIN_PASSWORD = 6
export const MAX_MEMBERS = 20
