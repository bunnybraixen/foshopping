<script setup lang="ts">
defineProps<{ message: string }>()
</script>

<template>
  <p v-if="message" role="alert" class="rounded-2xl bg-danger-soft px-4 py-3 font-semibold text-danger">
    {{ message }}
  </p>
</template>
