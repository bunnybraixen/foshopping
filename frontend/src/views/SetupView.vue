<script setup lang="ts">
import { computed, nextTick, ref } from 'vue'
import { ArrowLeft, Check, Plus, X } from '@lucide/vue'
import { useRouter } from 'vue-router'
import { api } from '@/api/client'
import { MAX_MEMBERS, type Member } from '@/api/types'
import ErrorNote from '@/components/ErrorNote.vue'
import MemberAvatar from '@/components/MemberAvatar.vue'
import PasswordField from '@/components/PasswordField.vue'
import { useAction } from '@/composables/action'
import { nextColor } from '@/composables/colors'
import { useSession } from '@/composables/session'

const router = useRouter()
const { load, signedIn, setupRequired } = useSession()
const { busy, error, run } = useAction()

const step = ref(1)
const members = ref<{ name: string; color: string }[]>([])
const newName = ref('')
const nameInput = ref<HTMLInputElement>()
const adminIndex = ref<number | null>(null)
const password = ref('')
const admin = computed(() => (adminIndex.value === null ? undefined : members.value[adminIndex.value]))

function addMember(): boolean {
  const name = newName.value.trim()
  error.value = ''
  if (!name) return true
  if (members.value.some((m) => m.name.toLowerCase() === name.toLowerCase())) {
    error.value = `${name} ya está en la lista.`
    return false
  }
  members.value.push({ name, color: nextColor(members.value.map((m) => m.color)) })
  newName.value = ''
  nextTick(() => nameInput.value?.focus())
  return true
}

function removeMember(index: number) {
  members.value.splice(index, 1)
  adminIndex.value = null
}

function goToAdmin() {
  // Someone may type the last name and press "Continuar" without pressing "+".
  if (addMember() && members.value.length) step.value = 2
}

function back() {
  error.value = ''
  step.value--
}

const finish = () =>
  run(async () => {
    try {
      const me = await api<Member>('POST', '/setup', {
        members: members.value,
        admin_index: adminIndex.value,
        admin_password: password.value,
      })
      signedIn(me)
    } catch (e) {
      // Someone else may have finished the setup first: then go to the sign-in screen.
      await load()
      if (setupRequired.value) throw e
    }
    await router.push({ name: 'home' })
  })
</script>

<template>
  <header class="mb-6">
    <div class="flex min-h-11 items-center gap-3">
      <button v-if="step > 1" class="-ml-2 grid size-11 place-items-center" aria-label="Volver" @click="back">
        <ArrowLeft />
      </button>
      <img v-else src="/icon.svg" alt="" class="size-11" />
      <p class="font-bold text-muted">Paso {{ step }} de 3</p>
    </div>
    <h1 class="mt-4 text-3xl font-extrabold">
      {{ ['¿Quiénes viven en casa?', '¿Quién administra?', `Contraseña de ${admin?.name}`][step - 1] }}
    </h1>
    <p class="mt-2 text-muted">
      {{
        [
          'Agrega a todos los que usarán la lista. Después podrás cambiarla.',
          'Esa persona marcará lo comprado y podrá agregar o quitar integrantes. Todos podrán pedir productos.',
          'Los demás crearán la suya la primera vez que entren.',
        ][step - 1]
      }}
    </p>
  </header>

  <form v-if="step === 1" class="grid gap-4" @submit.prevent="addMember">
    <ul v-if="members.length" class="card grid gap-1 py-3">
      <li v-for="(member, i) in members" :key="member.name" class="flex min-h-14 items-center gap-3">
        <MemberAvatar v-bind="member" />
        <span class="min-w-0 flex-1 font-bold break-words">{{ member.name }}</span>
        <button
          type="button"
          class="-mr-2 grid size-11 place-items-center text-muted"
          :aria-label="`Quitar a ${member.name}`"
          @click="removeMember(i)"
        >
          <X />
        </button>
      </li>
    </ul>
    <div v-if="members.length < MAX_MEMBERS" class="flex gap-2">
      <input
        ref="nameInput"
        v-model="newName"
        class="field"
        aria-label="Nombre"
        placeholder="Nombre"
        maxlength="30"
        autocomplete="off"
        autocapitalize="words"
        @input="error = ''"
      />
      <button class="btn btn-soft" aria-label="Agregar persona"><Plus /></button>
    </div>
    <ErrorNote :message="error" />
    <button type="button" class="btn btn-primary" :disabled="!members.length && !newName.trim()" @click="goToAdmin">
      Continuar
    </button>
  </form>

  <form v-else-if="step === 2" class="grid gap-3" @submit.prevent="step = 3">
    <label
      v-for="(member, i) in members"
      :key="member.name"
      class="card flex cursor-pointer items-center gap-3 border-2 border-transparent py-3 has-checked:border-leaf has-focus-visible:outline-3 has-focus-visible:outline-leaf"
    >
      <input v-model="adminIndex" type="radio" name="admin" :value="i" class="sr-only" />
      <MemberAvatar v-bind="member" />
      <span class="min-w-0 flex-1 font-bold break-words">{{ member.name }}</span>
      <Check v-if="adminIndex === i" class="text-leaf" aria-hidden="true" />
    </label>
    <button class="btn btn-primary mt-2" :disabled="adminIndex === null">Continuar</button>
  </form>

  <form v-else class="grid gap-4" @submit.prevent="finish">
    <PasswordField v-model="password" label="Crea tu contraseña" is-new />
    <ErrorNote :message="error" />
    <button class="btn btn-primary" :disabled="busy">Terminar</button>
  </form>
</template>
