<script setup lang="ts">
import { ShoppingBasket } from '@lucide/vue'
import { useSession } from '@/composables/session'

const { me } = useSession()
</script>

<template>
  <h1 class="text-3xl font-extrabold break-words">Hola, {{ me?.name }}</h1>
  <!-- Stage 3 replaces this with the shared list. -->
  <section class="card mt-6 grid justify-items-center gap-3 py-10 text-center">
    <ShoppingBasket class="size-14 text-leaf" aria-hidden="true" />
    <h2 class="text-xl font-extrabold">Aquí irá la lista de compras</h2>
    <p class="text-muted">Tu cuenta ya funciona. La lista llega en la próxima etapa.</p>
  </section>
</template>
