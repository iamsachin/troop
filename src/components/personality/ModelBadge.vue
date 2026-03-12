<script setup lang="ts">
import { computed } from "vue"
import { Badge } from "@/components/ui/badge"
import { getModelShortName } from "@/composables/useModelList"

const props = defineProps<{
  provider: "openai" | "anthropic"
  model: string
}>()

const label = computed(() => getModelShortName(props.model))

const providerClass = computed(() => {
  return props.provider === "openai"
    ? "bg-emerald-500/10 text-emerald-400 border-emerald-500/20"
    : "bg-amber-500/10 text-amber-400 border-amber-500/20"
})
</script>

<template>
  <Badge variant="outline" class="text-[10px] px-1.5 py-0" :class="providerClass">
    {{ label }}
  </Badge>
</template>
