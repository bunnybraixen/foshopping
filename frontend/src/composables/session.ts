import { readonly, ref } from 'vue'
import { api } from '@/api/client'
import type { Member, Status } from '@/api/types'

const me = ref<Member | null>(null)
const setupRequired = ref(false)

export function useSession() {
  async function load() {
    const status = await api<Status>('GET', '/status')
    me.value = status.me
    setupRequired.value = status.setup_required
  }

  function signedIn(member: Member) {
    me.value = member
    setupRequired.value = false
  }

  async function signOut() {
    await api('POST', '/auth/logout')
    me.value = null
  }

  return { me: readonly(me), setupRequired: readonly(setupRequired), load, signedIn, signOut }
}
