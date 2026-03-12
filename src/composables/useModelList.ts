import { ref, computed } from "vue"
import { getKey, type Provider } from "@/composables/useApiKeys"

export interface ModelOption {
  provider: Provider
  model: string
  label: string
}

export const MODELS: Record<Provider, ModelOption[]> = {
  openai: [
    { provider: "openai", model: "gpt-4o-mini", label: "GPT-4o Mini" },
    { provider: "openai", model: "gpt-4o", label: "GPT-4o" },
    { provider: "openai", model: "gpt-4.1-nano", label: "GPT-4.1 Nano" },
    { provider: "openai", model: "gpt-4.1-mini", label: "GPT-4.1 Mini" },
    { provider: "openai", model: "gpt-4.1", label: "GPT-4.1" },
    { provider: "openai", model: "o3-mini", label: "o3-mini" },
    { provider: "openai", model: "gpt-5-mini", label: "GPT-5 Mini" },
    { provider: "openai", model: "gpt-5.4", label: "GPT-5.4" },
  ],
  anthropic: [
    { provider: "anthropic", model: "claude-haiku-4-5-20251001", label: "Claude 4.5 Haiku" },
    { provider: "anthropic", model: "claude-sonnet-4-5-20250929", label: "Claude 4.5 Sonnet" },
    { provider: "anthropic", model: "claude-opus-4-5-20251101", label: "Claude 4.5 Opus" },
    { provider: "anthropic", model: "claude-sonnet-4-6", label: "Claude 4.6 Sonnet" },
    { provider: "anthropic", model: "claude-opus-4-6", label: "Claude 4.6 Opus" },
  ],
}

/** All models flattened into a single list. */
export const ALL_MODELS: ModelOption[] = [
  ...MODELS.openai,
  ...MODELS.anthropic,
]

/** Short display name mapping for model strings. */
const MODEL_SHORT_NAMES: Record<string, string> = Object.fromEntries(
  ALL_MODELS.map((m) => [m.model, m.label]),
)

export function getModelShortName(model: string): string {
  return MODEL_SHORT_NAMES[model] ?? model
}

export function useModelList() {
  const availableProviders = ref<Provider[]>([])

  async function refreshProviders() {
    const providers: Provider[] = []
    for (const p of ["openai", "anthropic"] as Provider[]) {
      const key = await getKey(p)
      if (key) providers.push(p)
    }
    availableProviders.value = providers
  }

  const availableModels = computed(() =>
    availableProviders.value.flatMap((p) => MODELS[p]),
  )

  function modelsForProvider(provider: Provider): ModelOption[] {
    return MODELS[provider] ?? []
  }

  return { availableProviders, availableModels, refreshProviders, modelsForProvider, MODELS }
}
