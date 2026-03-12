<script setup lang="ts">
import { ref, onMounted } from "vue"
import { toast } from "vue-sonner"
import { Loader2Icon, Trash2Icon, EyeIcon, EyeOffIcon } from "lucide-vue-next"
import { Input } from "@/components/ui/input"
import { Button } from "@/components/ui/button"
import { Label } from "@/components/ui/label"
import { Badge } from "@/components/ui/badge"
import {
  saveKey,
  getKey,
  deleteKey,
  validateKey,
  maskKey,
  type Provider,
} from "@/composables/useApiKeys"
import { markFirstLaunchComplete } from "@/router/index"
import { useRouter } from "vue-router"
import { useSettingsStore } from "@/stores/settings"

const props = defineProps<{
  isFirstLaunch: boolean
}>()

const router = useRouter()
const settingsStore = useSettingsStore()

interface ProviderState {
  provider: Provider
  label: string
  keyInput: string
  savedKey: string | null
  isValidating: boolean
  showKey: boolean
}

const providers = ref<ProviderState[]>([
  {
    provider: "openai",
    label: "OpenAI",
    keyInput: "",
    savedKey: null,
    isValidating: false,
    showKey: false,
  },
  {
    provider: "anthropic",
    label: "Anthropic",
    keyInput: "",
    savedKey: null,
    isValidating: false,
    showKey: false,
  },
])

onMounted(async () => {
  for (const p of providers.value) {
    const key = await getKey(p.provider)
    if (key) {
      p.savedKey = key
    }
  }
})

async function handleValidate(state: ProviderState) {
  if (!state.keyInput.trim()) {
    toast.error("Please enter an API key")
    return
  }

  state.isValidating = true
  try {
    console.log("[validate] calling validateKey for", state.provider)
    const result = await validateKey(state.provider, state.keyInput.trim())
    console.log("[validate] result:", JSON.stringify(result))
    if (result.valid) {
      await saveKey(state.provider, state.keyInput.trim())
      state.savedKey = state.keyInput.trim()
      state.keyInput = ""
      state.showKey = false
      toast.success(`${state.label} API key validated and saved`)

      // On first launch, auto-navigate to main view after first valid key
      if (props.isFirstLaunch) {
        markFirstLaunchComplete()
        settingsStore.completeFirstLaunch()
        router.push("/")
      }
    } else {
      toast.error(`Invalid API key: ${result.error || "Unknown error"}`)
    }
  } catch (err) {
    console.error("[validate] error:", err)
    toast.error(`Validation failed: ${err instanceof Error ? err.message : String(err)}`)
  } finally {
    state.isValidating = false
  }
}

async function handleDelete(state: ProviderState) {
  await deleteKey(state.provider)
  state.savedKey = null
  state.keyInput = ""
  toast.success(`${state.label} API key removed`)
}
</script>

<template>
  <div class="space-y-8">
    <div
      v-for="state in providers"
      :key="state.provider"
      class="space-y-4"
    >
      <!-- Provider header -->
      <div class="flex items-center justify-between">
        <h3 class="text-sm font-medium text-foreground">{{ state.label }}</h3>
        <Badge
          :variant="state.savedKey ? 'default' : 'secondary'"
          :class="state.savedKey ? 'bg-green-600/20 text-green-400 border-green-600/30' : ''"
        >
          {{ state.savedKey ? "Connected" : "Not configured" }}
        </Badge>
      </div>

      <!-- Saved key display -->
      <div v-if="state.savedKey" class="space-y-3">
        <div class="flex items-center gap-2">
          <div class="flex-1 rounded-md border border-border bg-muted/30 px-3 py-2 text-sm text-muted-foreground font-mono">
            {{ state.showKey ? state.savedKey : maskKey(state.savedKey) }}
          </div>
          <Button
            variant="ghost"
            size="icon-sm"
            @click="state.showKey = !state.showKey"
          >
            <EyeIcon v-if="!state.showKey" class="h-4 w-4" />
            <EyeOffIcon v-else class="h-4 w-4" />
          </Button>
          <Button
            variant="ghost"
            size="icon-sm"
            class="text-destructive hover:text-destructive"
            @click="handleDelete(state)"
          >
            <Trash2Icon class="h-4 w-4" />
          </Button>
        </div>
      </div>

      <!-- Key input form -->
      <div v-else class="space-y-3">
        <div class="space-y-1.5">
          <Label :for="`key-${state.provider}`" class="text-xs text-muted-foreground">
            API Key
          </Label>
          <div class="flex gap-2">
            <Input
              :id="`key-${state.provider}`"
              v-model="state.keyInput"
              type="password"
              :placeholder="`Enter your ${state.label} API key`"
              :disabled="state.isValidating"
              class="font-mono text-xs"
              @keyup.enter="handleValidate(state)"
            />
            <Button
              :disabled="state.isValidating || !state.keyInput.trim()"
              @click="handleValidate(state)"
            >
              <Loader2Icon v-if="state.isValidating" class="h-4 w-4 animate-spin" />
              <span v-else>Validate</span>
            </Button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
