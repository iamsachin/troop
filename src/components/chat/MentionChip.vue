<script setup lang="ts">
defineProps<{
  name: string
  color: string
}>()
</script>

<template>
  <span
    class="inline-flex items-center rounded-md px-1.5 py-0.5 text-xs font-semibold leading-tight"
    :style="{
      backgroundColor: color + '33',
      color: color,
    }"
  >@{{ name }}</span>
</template>
