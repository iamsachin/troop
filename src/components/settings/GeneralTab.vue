<script setup lang="ts">
import { ref, computed, onMounted } from "vue"
import { useTheme, type ThemeMode } from "@/composables/useTheme"
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group"
import { Label } from "@/components/ui/label"
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectLabel,
  SelectSeparator,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Icon } from "@iconify/vue"
import { invoke } from "@tauri-apps/api/core"
import { toast } from "vue-sonner"
import { MODELS, ALL_MODELS } from "@/composables/useModelList"

const { mode } = useTheme()

const themeOptions: { value: ThemeMode; label: string; icon: string }[] = [
  { value: "system", label: "System", icon: "lucide:monitor" },
  { value: "dark", label: "Dark", icon: "lucide:moon" },
  { value: "light", label: "Light", icon: "lucide:sun" },
]

const effectiveTheme = computed(() => {
  if (mode.value === "system") {
    const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches
    return prefersDark ? "Dark" : "Light"
  }
  return mode.value === "dark" ? "Dark" : "Light"
})

// Combined value: "provider:model"
const selectedModel = ref("")

// Inter-reply setting
const interReplyOptions = [
  { value: "0", label: "Disabled" },
  { value: "1", label: "1 round" },
  { value: "2", label: "2 rounds" },
  { value: "3", label: "3 rounds" },
]
const maxInterReplies = ref("1")

const openaiModels = MODELS.openai
const anthropicModels = MODELS.anthropic

onMounted(async () => {
  let provider = ""
  let model = ""
  try {
    const resp = await invoke<string>("proxy_request", {
      path: "api/settings/relevance_checker_provider",
    })
    provider = JSON.parse(resp).value ?? ""
  } catch { /* not set */ }
  try {
    const resp = await invoke<string>("proxy_request", {
      path: "api/settings/relevance_checker_model",
    })
    model = JSON.parse(resp).value ?? ""
  } catch { /* not set */ }

  if (provider && model) {
    selectedModel.value = `${provider}:${model}`
  }

  // Load max_inter_replies setting
  try {
    const irResp = await invoke<string>("proxy_request", {
      path: "api/settings/max_inter_replies",
    })
    maxInterReplies.value = JSON.parse(irResp).value ?? "1"
  } catch { /* not set, use default */ }
})

async function handleModelChange(value: string) {
  selectedModel.value = value
  const [provider, model] = value.split(":")
  try {
    await invoke("proxy_request", {
      path: "api/settings/relevance_checker_provider",
      method: "PUT",
      body: JSON.stringify({ value: provider }),
    })
    await invoke("proxy_request", {
      path: "api/settings/relevance_checker_model",
      method: "PUT",
      body: JSON.stringify({ value: model }),
    })
    const entry = ALL_MODELS.find(m => m.provider === provider && m.model === model)
    toast.success(`Evaluation model set to ${entry?.label ?? model}`)
  } catch (err) {
    toast.error(`Failed to save: ${err instanceof Error ? err.message : String(err)}`)
  }
}

async function handleInterReplyChange(value: string) {
  maxInterReplies.value = value
  try {
    await invoke("proxy_request", {
      path: "api/settings/max_inter_replies",
      method: "PUT",
      body: JSON.stringify({ value }),
    })
    const label = interReplyOptions.find(o => o.value === value)?.label ?? value
    toast.success(`Inter-replies set to ${label}`)
  } catch (err) {
    toast.error(`Failed to save: ${err instanceof Error ? err.message : String(err)}`)
  }
}
</script>

<template>
  <div class="space-y-6">
    <div class="space-y-4">
      <div>
        <h3 class="text-sm font-medium text-foreground">Appearance</h3>
        <p class="mt-1 text-xs text-muted-foreground">
          Choose how Troop looks on your device.
        </p>
      </div>

      <ToggleGroup
        type="single"
        :model-value="mode"
        @update:model-value="(val: string) => { if (val) mode = val as ThemeMode }"
        class="justify-start"
      >
        <ToggleGroupItem
          v-for="opt in themeOptions"
          :key="opt.value"
          :value="opt.value"
          :aria-label="opt.label"
          class="gap-2 px-4"
        >
          <Icon :icon="opt.icon" class="h-4 w-4" />
          <span>{{ opt.label }}</span>
        </ToggleGroupItem>
      </ToggleGroup>

      <p class="text-xs text-muted-foreground">
        Currently: {{ effectiveTheme }}
      </p>
    </div>

    <!-- Evaluation Model -->
    <div class="space-y-4">
      <div>
        <h3 class="text-sm font-medium text-foreground">Evaluation Model</h3>
        <p class="mt-1 text-xs text-muted-foreground">
          The model used for relevance checking when multiple personalities are active.
          A fast, cheap model is recommended. Defaults to GPT-4o Mini if not set.
        </p>
      </div>

      <div class="max-w-xs">
        <Label for="eval-model" class="text-xs text-muted-foreground sr-only">Model</Label>
        <Select :model-value="selectedModel" @update:model-value="handleModelChange">
          <SelectTrigger id="eval-model" class="text-xs">
            <SelectValue placeholder="GPT-4o Mini (default)" />
          </SelectTrigger>
          <SelectContent>
            <SelectGroup>
              <SelectLabel>OpenAI</SelectLabel>
              <SelectItem
                v-for="m in openaiModels"
                :key="m.model"
                :value="`${m.provider}:${m.model}`"
                class="text-xs"
              >
                {{ m.label }}
              </SelectItem>
            </SelectGroup>
            <SelectSeparator />
            <SelectGroup>
              <SelectLabel>Anthropic</SelectLabel>
              <SelectItem
                v-for="m in anthropicModels"
                :key="m.model"
                :value="`${m.provider}:${m.model}`"
                class="text-xs"
              >
                {{ m.label }}
              </SelectItem>
            </SelectGroup>
          </SelectContent>
        </Select>
      </div>
    </div>

    <!-- Personality Inter-Replies -->
    <div class="space-y-4">
      <div>
        <h3 class="text-sm font-medium text-foreground">Personality Inter-Replies</h3>
        <p class="mt-1 text-xs text-muted-foreground">
          Maximum rounds of replies between personalities after responding to your message.
          Set to 0 to disable.
        </p>
      </div>

      <div class="max-w-xs">
        <Label for="inter-replies" class="text-xs text-muted-foreground sr-only">Inter-Replies</Label>
        <Select :model-value="maxInterReplies" @update:model-value="handleInterReplyChange">
          <SelectTrigger id="inter-replies" class="text-xs">
            <SelectValue placeholder="1 round (default)" />
          </SelectTrigger>
          <SelectContent>
            <SelectGroup>
              <SelectItem
                v-for="opt in interReplyOptions"
                :key="opt.value"
                :value="opt.value"
                class="text-xs"
              >
                {{ opt.label }}
              </SelectItem>
            </SelectGroup>
          </SelectContent>
        </Select>
      </div>
    </div>
  </div>
</template>
