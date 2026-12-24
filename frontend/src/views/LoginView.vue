<script setup lang="ts">
import { ref } from 'vue'
import { ArrowLeft } from '@lucide/vue'
import { useRouter } from 'vue-router'
import { api, ApiError } from '@/api/client'
import type { Member } from '@/api/types'
import ErrorNote from '@/components/ErrorNote.vue'
import MemberAvatar from '@/components/MemberAvatar.vue'
import PasswordField from '@/components/PasswordField.vue'
import { useAction } from '@/composables/action'
import { useSession } from '@/composables/session'

const router = useRouter()
const { signedIn } = useSession()
const { busy, error, run } = useAction()

const members = ref<Member[]>([])
const selected = ref<Member | null>(null)
const password = ref('')

async function loadMembers() {
  members.value = await api<Member[]>('GET', '/members')
}
run(loadMembers)

function select(member: Member | null) {
  selected.value = member
  password.value = ''
  error.value = ''
}

const enter = () =>
  run(async () => {
    const member = selected.value!
    try {
      signedIn(
        await api<Member>('POST', member.has_password ? '/auth/login' : '/auth/claim', {
          member_id: member.id,
          password: password.value,
        }),
      )
    } catch (e) {
      // The list was outdated: the password was created or reset, or the member was removed.
      if (e instanceof ApiError && [404, 409].includes(e.status)) {
        await loadMembers()
        selected.value = members.value.find((m) => m.id === member.id) ?? null
      }
      throw e
    }
    await router.push({ name: 'home' })
  })
</script>

<template>
  <template v-if="!selected">
    <header class="mb-8 text-center">
      <img src="/icon.svg" alt="" class="mx-auto size-16" />
      <h1 class="mt-4 text-3xl font-extrabold">¿Quién eres?</h1>
    </header>
    <ErrorNote :message="error" class="mb-4" />
    <button v-if="error" class="btn btn-soft mb-4 w-full" @click="run(loadMembers)">Reintentar</button>
    <ul class="grid grid-cols-2 gap-3">
      <li v-for="member in members" :key="member.id">
        <button
          class="card flex h-full w-full flex-col items-center gap-3 transition active:scale-[0.98]"
          @click="select(member)"
        >
          <MemberAvatar :name="member.name" :color="member.color" large />
          <span class="max-w-full font-bold break-words">{{ member.name }}</span>
        </button>
      </li>
    </ul>
  </template>

  <form v-else class="grid gap-5" @submit.prevent="enter">
    <button type="button" class="-ml-2 grid size-11 place-items-center" aria-label="Volver" @click="select(null)">
      <ArrowLeft />
    </button>
    <header class="grid justify-items-center gap-3 text-center">
      <MemberAvatar :name="selected.name" :color="selected.color" large />
      <h1 class="max-w-full text-3xl font-extrabold break-words">Hola, {{ selected.name }}</h1>
      <p v-if="!selected.has_password" class="text-muted">
        Es tu primera vez aquí. Crea una contraseña que solo sepas tú.
      </p>
    </header>
    <PasswordField
      :key="String(selected.has_password)"
      v-model="password"
      :label="selected.has_password ? 'Tu contraseña' : 'Crea tu contraseña'"
      :is-new="!selected.has_password"
    />
    <ErrorNote :message="error" />
    <button class="btn btn-primary" :disabled="busy">
      {{ selected.has_password ? 'Entrar' : 'Crear y entrar' }}
    </button>
    <p v-if="selected.has_password" class="text-center text-base text-muted">
      ¿La olvidaste? Pídele al administrador que la restablezca.
    </p>
  </form>
</template>
