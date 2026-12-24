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

export const MIN_PASSWORD = 6
export const MAX_MEMBERS = 20
