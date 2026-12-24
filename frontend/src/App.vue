<script setup lang="ts">
import { getCurrentInstance, ref, watch } from 'vue'
import { CircleUserRound, History, ListChecks } from '@lucide/vue'
import { whenSessionEnds } from '@/api/client'
import { useAction } from '@/composables/action'
import { onServerChange, startLive, stopLive } from '@/composables/live'
import { useSession } from '@/composables/session'
import { router } from '@/router'

const { me, load, forget } = useSession()
const { busy, error, run } = useAction()
const app = getCurrentInstance()!.appContext.app
const ready = ref(false)

// The router starts only once we know who is here, so no wrong screen flashes by.
const start = () =>
  run(async () => {
    await load()
    app.use(router)
    await router.isReady()
    ready.value = true
  })
start()

watch(me, (now) => (now ? startLive() : stopLive()))

// Someone may have been made administrator, renamed or signed out from another phone.
onServerChange(async () => {
  if (!me.value) return
  await load().catch(() => {}) // Offline: the current screen already says so.
  if (!me.value) router.push({ name: 'login' })
})

whenSessionEnds(() => {
  forget()
  router.push({ name: 'login' })
})
</script>

<template>
  <div v-if="!ready" class="grid min-h-dvh place-items-center p-6 text-center">
    <div v-if="error" class="grid gap-4">
      <p role="alert">{{ error }}</p>
      <button class="btn btn-primary" :disabled="busy" @click="start">Reintentar</button>
    </div>
    <img v-else src="/icon.svg" alt="Cargando" class="size-16 animate-pulse" />
  </div>
  <template v-else>
    <main class="mx-auto max-w-lg px-4 pt-6" :class="me ? 'pb-32' : 'pb-10'">
      <RouterView />
    </main>
    <nav
      v-if="me"
      class="fixed inset-x-0 bottom-0 border-t border-line bg-white pb-[env(safe-area-inset-bottom)]"
    >
      <div class="mx-auto grid max-w-lg grid-cols-3">
        <RouterLink
          v-for="tab in [
            { name: 'home', label: 'Lista', icon: ListChecks },
            { name: 'history', label: 'Historial', icon: History },
            { name: 'profile', label: 'Perfil', icon: CircleUserRound },
          ]"
          :key="tab.name"
          :to="{ name: tab.name }"
          class="flex min-h-16 flex-col items-center justify-center text-base font-bold text-muted -outline-offset-4!"
          exact-active-class="text-leaf!"
        >
          <component :is="tab.icon" class="size-6" aria-hidden="true" />
          {{ tab.label }}
        </RouterLink>
      </div>
    </nav>
  </template>
</template>
