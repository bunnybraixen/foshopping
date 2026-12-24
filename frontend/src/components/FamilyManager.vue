<script setup lang="ts">
import { ref } from 'vue'
import { ChevronDown, Plus } from '@lucide/vue'
import { api } from '@/api/client'
import type { Member } from '@/api/types'
import ErrorNote from '@/components/ErrorNote.vue'
import MemberAvatar from '@/components/MemberAvatar.vue'
import { useAction } from '@/composables/action'
import { nextColor } from '@/composables/colors'
import { onServerChange } from '@/composables/live'
import { useSession } from '@/composables/session'

const { me, load } = useSession()
const { busy, error, run } = useAction()

const members = ref<Member[]>([])
const openId = ref<number | null>(null)
const rename = ref('')
const newName = ref('')
/** The action waiting for a second tap, such as "remove". */
const confirming = ref('')

async function refresh() {
  members.value = await api<Member[]>('GET', '/members')
}
run(refresh)
onServerChange(() => refresh().catch(() => {}))

function toggle(member: Member) {
  openId.value = openId.value === member.id ? null : member.id
  rename.value = member.name
  confirming.value = ''
  error.value = ''
}

function change(action: () => Promise<unknown>) {
  return run(async () => {
    await action()
    openId.value = null
    confirming.value = ''
    await Promise.all([refresh(), load()])
  })
}

function confirmThen(name: string, action: () => Promise<unknown>) {
  if (confirming.value === name) return change(action)
  confirming.value = name
}

const add = () =>
  change(async () => {
    const color = nextColor(members.value.map((m) => m.color))
    await api('POST', '/members', { name: newName.value, color })
    newName.value = ''
  })
</script>

<template>
  <section class="card grid gap-3">
    <h2 class="text-xl font-extrabold">Familia</h2>
    <ul class="divide-y divide-line">
      <li v-for="member in members" :key="member.id">
        <button
          class="flex min-h-16 w-full items-center gap-3 text-left"
          :aria-expanded="openId === member.id"
          @click="toggle(member)"
        >
          <MemberAvatar :name="member.name" :color="member.color" />
          <span class="min-w-0 flex-1">
            <span class="block font-bold break-words">{{ member.name }}</span>
            <span v-if="member.is_admin || !member.has_password" class="block text-base text-muted">
              {{ member.is_admin ? 'Administrador' : 'Aún no ha entrado' }}
            </span>
          </span>
          <ChevronDown class="text-muted transition" :class="openId === member.id && 'rotate-180'" aria-hidden="true" />
        </button>

        <div v-if="openId === member.id" class="grid gap-2 pb-4">
          <form
            class="flex gap-2"
            @submit.prevent="change(() => api('PATCH', `/members/${member.id}`, { name: rename }))"
          >
            <input v-model="rename" class="field" aria-label="Nombre" maxlength="30" required />
            <button class="btn btn-soft" :disabled="busy">Guardar</button>
          </form>
          <template v-if="member.id !== me?.id">
            <button
              v-if="member.is_admin || member.has_password"
              class="btn btn-soft"
              :disabled="busy"
              @click="
                confirmThen('role', () => api('PATCH', `/members/${member.id}`, { is_admin: !member.is_admin }))
              "
            >
              {{
                confirming === 'role'
                  ? 'Toca otra vez para confirmar'
                  : member.is_admin
                    ? 'Quitar como administrador'
                    : 'Hacer administrador'
              }}
            </button>
            <template v-if="!member.is_admin">
              <button
                v-if="member.has_password"
                class="btn btn-soft"
                :disabled="busy"
                @click="confirmThen('reset', () => api('POST', `/members/${member.id}/reset-password`))"
              >
                {{ confirming === 'reset' ? 'Toca otra vez para confirmar' : 'Restablecer contraseña' }}
              </button>
              <button
                class="btn btn-danger"
                :disabled="busy"
                @click="confirmThen('remove', () => api('DELETE', `/members/${member.id}`))"
              >
                {{ confirming === 'remove' ? 'Toca otra vez para confirmar' : 'Quitar de la familia' }}
              </button>
            </template>
          </template>
        </div>
      </li>
    </ul>
    <ErrorNote :message="error" />
    <form class="flex gap-2" @submit.prevent="add">
      <input
        v-model="newName"
        class="field"
        aria-label="Nombre de la nueva persona"
        placeholder="Agregar persona"
        maxlength="30"
        autocomplete="off"
        autocapitalize="words"
        required
      />
      <button class="btn btn-soft" :disabled="busy" aria-label="Agregar persona"><Plus /></button>
    </form>
  </section>
</template>
