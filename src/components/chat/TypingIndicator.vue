<script setup lang="ts">
import AvatarCircle from "@/components/personality/AvatarCircle.vue"
import type { Personality } from "@/types/models"

defineProps<{
  personality: Personality
}>()
</script>

<template>
  <div class="flex items-center gap-3 px-4 py-3" :style="{ borderLeft: `3px solid ${personality.avatar_color}` }">
    <AvatarCircle
      :name="personality.name"
      :color="personality.avatar_color"
      size="sm"
    />
    <div class="flex items-center gap-1">
      <span class="typing-dot h-1.5 w-1.5 rounded-full bg-muted-foreground" style="animation-delay: 0ms" />
      <span class="typing-dot h-1.5 w-1.5 rounded-full bg-muted-foreground" style="animation-delay: 150ms" />
      <span class="typing-dot h-1.5 w-1.5 rounded-full bg-muted-foreground" style="animation-delay: 300ms" />
    </div>
  </div>
</template>

<style scoped>
.typing-dot {
  animation: typing-pulse 1.2s ease-in-out infinite;
}

@keyframes typing-pulse {
  0%, 60%, 100% {
    opacity: 0.3;
    transform: scale(0.8);
  }
  30% {
    opacity: 1;
    transform: scale(1);
  }
}
</style>
