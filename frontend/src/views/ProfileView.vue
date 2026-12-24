<script setup lang="ts">
import { ref } from 'vue'
import { LogOut } from '@lucide/vue'
import { useRouter } from 'vue-router'
import { api } from '@/api/client'
import ErrorNote from '@/components/ErrorNote.vue'
import FamilyManager from '@/components/FamilyManager.vue'
import MemberAvatar from '@/components/MemberAvatar.vue'
import PasswordField from '@/components/PasswordField.vue'
import { useAction } from '@/composables/action'
import { useSession } from '@/composables/session'

const router = useRouter()
const { me, signOut } = useSession()
const { busy, error, run } = useAction()

const current = ref('')
const next = ref('')
const editing = ref(false)
const saved = ref(false)

const changePassword = () =>
  run(async () => {
    await api('POST', '/auth/password', { current_password: current.value, new_password: next.value })
    current.value = next.value = ''
    editing.value = false
    saved.value = true
  })

const leave = () =>
  run(async () => {
    await signOut()
    await router.push({ name: 'login' })
  })
</script>

<template>
  <div v-if="me" class="grid gap-5">
    <header class="flex items-center gap-4">
      <MemberAvatar :name="me.name" :color="me.color" large />
      <div class="min-w-0">
        <h1 class="text-3xl font-extrabold break-words">{{ me.name }}</h1>
        <p v-if="me.is_admin" class="text-muted">Administrador</p>
      </div>
    </header>

    <FamilyManager v-if="me.is_admin" />

    <section class="card grid gap-4">
      <h2 class="text-xl font-extrabold">Mi cuenta</h2>
      <p v-if="saved" role="status" class="rounded-2xl bg-leaf-soft px-4 py-3 font-semibold text-leaf-dark">
        Contraseña cambiada. Se cerró la sesión en tus otros dispositivos.
      </p>
      <form v-if="editing" class="grid gap-4" @submit.prevent="changePassword">
        <PasswordField v-model="current" label="Contraseña actual" />
        <PasswordField v-model="next" label="Contraseña nueva" is-new />
        <div class="grid grid-cols-2 gap-2">
          <button type="button" class="btn btn-soft" @click="editing = false">Cancelar</button>
          <button class="btn btn-primary" :disabled="busy">Guardar</button>
        </div>
      </form>
      <button v-else class="btn btn-soft" @click="((editing = true), (saved = false))">Cambiar contraseña</button>
      <ErrorNote :message="error" />
      <button class="btn btn-danger" :disabled="busy" @click="leave">
        <LogOut class="size-5" aria-hidden="true" /> Cerrar sesión
      </button>
    </section>
  </div>
</template>
