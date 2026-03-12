import { ref, computed } from "vue"
import { getKey, type Provider } from "@/composables/useApiKeys"

export interface ModelOption {
  provider: Provider
  model: string
  label: string
}

export const MODELS: Record<Provider, ModelOption[]> = {
  openai: [
    { provider: "openai", model: "gpt-4o", label: "GPT-4o" },
    { provider: "openai", model: "gpt-4o-mini", label: "GPT-4o Mini" },
    { provider: "openai", model: "gpt-4.1", label: "GPT-4.1" },
    { provider: "openai", model: "gpt-4.1-mini", label: "GPT-4.1 Mini" },
    { provider: "openai", model: "o3-mini", label: "o3-mini" },
  ],
  anthropic: [
    { provider: "anthropic", model: "claude-sonnet-4-20250514", label: "Claude Sonnet 4" },
    { provider: "anthropic", model: "claude-haiku-4-5-20251001", label: "Claude Haiku 4.5" },
    { provider: "anthropic", model: "claude-opus-4-20250514", label: "Claude Opus 4" },
  ],
}

/** Short display name mapping for model strings. */
const MODEL_SHORT_NAMES: Record<string, string> = {
  "gpt-4o": "GPT-4o",
  "gpt-4o-mini": "GPT-4o Mini",
  "gpt-4.1": "GPT-4.1",
  "gpt-4.1-mini": "GPT-4.1 Mini",
  "o3-mini": "o3-mini",
  "claude-sonnet-4-20250514": "Sonnet 4",
  "claude-haiku-4-5-20251001": "Haiku 4.5",
  "claude-opus-4-20250514": "Opus 4",
}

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
