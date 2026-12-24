import { createRouter, createWebHistory } from 'vue-router'
import { useSession } from '@/composables/session'
import HistoryView from '@/views/HistoryView.vue'
import HomeView from '@/views/HomeView.vue'
import LoginView from '@/views/LoginView.vue'
import ProfileView from '@/views/ProfileView.vue'
import SetupView from '@/views/SetupView.vue'

/** Where someone must be, given their situation; null when they may go where they asked. */
export function redirectFor(name: unknown, setupRequired: boolean, signedIn: boolean): string | null {
  const allowed = setupRequired ? 'setup' : signedIn ? null : 'login'
  if (allowed) return name === allowed ? null : allowed
  return name === 'setup' || name === 'login' ? 'home' : null
}

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'home', component: HomeView },
    { path: '/historial', name: 'history', component: HistoryView },
    { path: '/perfil', name: 'profile', component: ProfileView },
    { path: '/entrar', name: 'login', component: LoginView },
    { path: '/configurar', name: 'setup', component: SetupView },
    { path: '/:rest(.*)', redirect: '/' },
  ],
})

router.beforeEach((to) => {
  const { me, setupRequired } = useSession()
  const name = redirectFor(to.name, setupRequired.value, me.value !== null)
  return name ? { name } : true
})
