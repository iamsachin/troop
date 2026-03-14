<script setup lang="ts">
import { ref, computed, watch } from "vue"
import { invoke } from "@tauri-apps/api/core"
import { Icon } from "@iconify/vue"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Textarea } from "@/components/ui/textarea"
import { Slider } from "@/components/ui/slider"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import KnowledgeTab from "@/components/personality/KnowledgeTab.vue"
import McpTab from "@/components/personality/McpTab.vue"
import { usePersonalityStore } from "@/stores/personalities"
import { useModelList } from "@/composables/useModelList"
import { getKey, type Provider } from "@/composables/useApiKeys"
import { AVATAR_COLORS, TALKATIVENESS_LEVELS, RELEVANCY_LEVELS } from "@/types/models"
import type { Personality } from "@/types/models"

const props = defineProps<{
  open: boolean
  editingPersonality: Personality | null
}>()

const emit = defineEmits<{
  "update:open": [value: boolean]
  saved: [personality: Personality]
}>()

const personalityStore = usePersonalityStore()
const { availableProviders, refreshProviders, modelsForProvider } = useModelList()

// Form state
const name = ref("")
const avatarColor = ref(AVATAR_COLORS[6]) // indigo default
const provider = ref<Provider | "">("")
const model = ref("")
const talkativeness = ref([0.5]) // Slider expects array, 0-1 continuous
const relevancy = ref([0.5]) // 0-1 continuous
const tokenLimit = ref<string>("") // empty = unlimited
const messageLimit = ref<string>("") // empty = unlimited
const rawPrompt = ref("")
const refinedPrompt = ref("")
const showRefined = ref(false)
const refining = ref(false)
const saving = ref(false)

const isEdit = computed(() => props.editingPersonality !== null)
const title = computed(() => isEdit.value ? "Edit Personality" : "Create Personality")

const canSave = computed(() => {
  return name.value.trim() !== "" && provider.value !== "" && model.value !== ""
})

const canRefine = computed(() => {
  return rawPrompt.value.trim().length > 0 && provider.value !== ""
})

const availableModels = computed(() => {
  if (!provider.value) return []
  return modelsForProvider(provider.value as Provider)
})

// Reset form when modal opens/closes or editing personality changes
watch(() => props.open, async (isOpen) => {
  if (isOpen) {
    await refreshProviders()
    if (props.editingPersonality) {
      fillFromPersonality(props.editingPersonality)
    } else {
      resetForm()
    }
  }
})

function fillFromPersonality(p: Personality) {
  name.value = p.name
  avatarColor.value = p.avatar_color
  provider.value = p.provider
  model.value = p.model
  talkativeness.value = [p.talkativeness]
  relevancy.value = [p.relevancy ?? 0.5]
  tokenLimit.value = p.token_limit != null ? String(p.token_limit) : ""
  messageLimit.value = p.message_limit != null ? String(p.message_limit) : ""
  rawPrompt.value = p.system_prompt_raw
  refinedPrompt.value = p.system_prompt_refined ?? ""
  showRefined.value = !!p.system_prompt_refined
}

function resetForm() {
  name.value = ""
  avatarColor.value = AVATAR_COLORS[6]
  provider.value = ""
  model.value = ""
  talkativeness.value = [0.5]
  relevancy.value = [0.5]
  tokenLimit.value = ""
  messageLimit.value = ""
  rawPrompt.value = ""
  refinedPrompt.value = ""
  showRefined.value = false
}

// Reset model when provider changes
watch(provider, () => {
  if (!isEdit.value) {
    model.value = ""
  }
})

async function handleRefine() {
  if (!canRefine.value || !provider.value) return
  refining.value = true
  try {
    const apiKey = await getKey(provider.value as Provider)
    if (!apiKey) {
      return
    }
    const response = await invoke<string>("proxy_request", {
      path: "api/refine",
      body: JSON.stringify({
        raw_prompt: rawPrompt.value,
        name: name.value.trim(),
        provider: provider.value,
        api_key: apiKey,
      }),
    })
    const data = JSON.parse(response) as { refined_prompt: string }
    refinedPrompt.value = data.refined_prompt
    showRefined.value = true
  } catch (err) {
    console.error("Refine error:", err)
  } finally {
    refining.value = false
  }
}

async function handleSave() {
  if (!canSave.value || saving.value) return
  saving.value = true
  try {
    const payload = {
      name: name.value.trim(),
      avatar_color: avatarColor.value,
      system_prompt_raw: rawPrompt.value,
      system_prompt_refined: refinedPrompt.value || null,
      provider: provider.value as "openai" | "anthropic",
      model: model.value,
      talkativeness: talkativeness.value[0],
      relevancy: relevancy.value[0],
      token_limit: tokenLimit.value ? parseInt(tokenLimit.value, 10) : null,
      message_limit: messageLimit.value ? parseInt(messageLimit.value, 10) : null,
    }

    let result: Personality | null
    if (isEdit.value && props.editingPersonality) {
      result = await personalityStore.update(props.editingPersonality.id, payload)
    } else {
      result = await personalityStore.create(payload)
    }

    if (result) {
      emit("saved", result)
      emit("update:open", false)
    }
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <Dialog :open="open" @update:open="emit('update:open', $event)">
    <DialogContent class="sm:!max-w-2xl max-h-[85vh] overflow-y-auto overflow-x-hidden">
      <DialogHeader>
        <DialogTitle>{{ title }}</DialogTitle>
        <DialogDescription>
          {{ isEdit ? "Update this personality's configuration." : "Set up a new AI personality with a custom system prompt." }}
        </DialogDescription>
      </DialogHeader>

      <!-- Tabbed layout for editing; plain form for creating -->
      <Tabs v-if="isEdit && editingPersonality" default-value="general" class="min-w-0 overflow-hidden py-2">
        <TabsList class="grid w-full grid-cols-3">
          <TabsTrigger value="general">General</TabsTrigger>
          <TabsTrigger value="knowledge">Knowledge</TabsTrigger>
          <TabsTrigger value="mcp">MCP</TabsTrigger>
        </TabsList>

        <TabsContent value="general" class="space-y-5 pt-2">
          <!-- General form fields (shared with create mode below) -->
          <!-- Avatar color picker -->
          <div class="space-y-2">
            <Label>Avatar Color</Label>
            <div class="flex flex-wrap gap-2">
              <button
                v-for="color in AVATAR_COLORS"
                :key="color"
                class="h-8 w-8 rounded-full transition-all"
                :class="avatarColor === color ? 'ring-2 ring-primary ring-offset-2 ring-offset-background scale-110' : 'hover:scale-105'"
                :style="{ backgroundColor: color }"
                @click="avatarColor = color"
              />
            </div>
          </div>
          <div class="space-y-2">
            <Label for="personality-name">Name</Label>
            <Input id="personality-name" v-model="name" placeholder="e.g. Code Reviewer" />
          </div>
          <div class="space-y-2">
            <Label>Provider</Label>
            <Select v-model="provider">
              <SelectTrigger><SelectValue placeholder="Select provider" /></SelectTrigger>
              <SelectContent>
                <SelectItem v-for="p in availableProviders" :key="p" :value="p">
                  {{ p === "openai" ? "OpenAI" : "Anthropic" }}
                </SelectItem>
              </SelectContent>
            </Select>
            <p v-if="availableProviders.length === 0" class="text-xs text-muted-foreground">No API keys configured. Add keys in Settings.</p>
          </div>
          <div class="space-y-2">
            <Label>Model</Label>
            <Select v-model="model" :disabled="!provider">
              <SelectTrigger><SelectValue placeholder="Select model" /></SelectTrigger>
              <SelectContent>
                <SelectItem v-for="m in availableModels" :key="m.model" :value="m.model">{{ m.label }}</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div class="space-y-3">
            <Label>Talkativeness</Label>
            <Slider v-model="talkativeness" :min="0" :max="1" :step="0.25" />
            <div class="flex justify-between text-xs text-muted-foreground px-0.5">
              <span v-for="level in TALKATIVENESS_LEVELS" :key="level.value">{{ level.label }}</span>
            </div>
          </div>
          <div class="space-y-3">
            <Label>Relevancy</Label>
            <Slider v-model="relevancy" :min="0" :max="1" :step="0.25" />
            <div class="flex justify-between text-xs text-muted-foreground px-0.5">
              <span v-for="level in RELEVANCY_LEVELS" :key="level.value">{{ level.label }}</span>
            </div>
          </div>
          <div class="space-y-3">
            <Label>Limits</Label>
            <div class="grid grid-cols-2 gap-3">
              <div class="space-y-1.5">
                <Label class="text-xs text-muted-foreground">Token limit per conversation</Label>
                <Input v-model="tokenLimit" type="number" placeholder="Unlimited" min="0" />
              </div>
              <div class="space-y-1.5">
                <Label class="text-xs text-muted-foreground">Message limit per conversation</Label>
                <Input v-model="messageLimit" type="number" placeholder="Unlimited" min="0" />
              </div>
            </div>
          </div>
          <div class="space-y-2">
            <div class="flex items-center justify-between">
              <Label for="raw-prompt">System Prompt</Label>
              <span class="text-xs text-muted-foreground">{{ rawPrompt.length }} chars</span>
            </div>
            <Textarea id="raw-prompt" v-model="rawPrompt" placeholder="Describe what this personality should do..." :rows="4" />
            <Button variant="outline" size="sm" :disabled="!canRefine || refining" @click="handleRefine">
              <Icon :icon="refining ? 'lucide:loader-2' : 'lucide:sparkles'" class="mr-1.5 h-3.5 w-3.5" :class="refining ? 'animate-spin' : ''" />
              {{ refining ? "Refining..." : "Refine with AI" }}
            </Button>
          </div>
          <div v-if="showRefined" class="space-y-2">
            <div class="flex items-center justify-between">
              <Label for="refined-prompt">Refined Prompt</Label>
              <span class="text-xs text-muted-foreground">{{ refinedPrompt.length }} chars</span>
            </div>
            <Textarea id="refined-prompt" v-model="refinedPrompt" placeholder="Refined system prompt will appear here..." :rows="5" />
          </div>
        </TabsContent>

        <TabsContent value="knowledge" class="min-w-0 overflow-hidden pt-2">
          <KnowledgeTab :personality-id="editingPersonality!.id" />
        </TabsContent>

        <TabsContent value="mcp" class="min-w-0 overflow-hidden pt-2">
          <McpTab :personality-id="editingPersonality!.id" />
        </TabsContent>
      </Tabs>

      <!-- Create mode: no tabs, just the general form -->
      <div v-else class="space-y-5 py-2">
        <div class="space-y-2">
          <Label>Avatar Color</Label>
          <div class="flex flex-wrap gap-2">
            <button
              v-for="color in AVATAR_COLORS"
              :key="color"
              class="h-8 w-8 rounded-full transition-all"
              :class="avatarColor === color ? 'ring-2 ring-primary ring-offset-2 ring-offset-background scale-110' : 'hover:scale-105'"
              :style="{ backgroundColor: color }"
              @click="avatarColor = color"
            />
          </div>
        </div>
        <div class="space-y-2">
          <Label for="personality-name">Name</Label>
          <Input id="personality-name" v-model="name" placeholder="e.g. Code Reviewer" />
        </div>
        <div class="space-y-2">
          <Label>Provider</Label>
          <Select v-model="provider">
            <SelectTrigger><SelectValue placeholder="Select provider" /></SelectTrigger>
            <SelectContent>
              <SelectItem v-for="p in availableProviders" :key="p" :value="p">
                {{ p === "openai" ? "OpenAI" : "Anthropic" }}
              </SelectItem>
            </SelectContent>
          </Select>
          <p v-if="availableProviders.length === 0" class="text-xs text-muted-foreground">No API keys configured. Add keys in Settings.</p>
        </div>
        <div class="space-y-2">
          <Label>Model</Label>
          <Select v-model="model" :disabled="!provider">
            <SelectTrigger><SelectValue placeholder="Select model" /></SelectTrigger>
            <SelectContent>
              <SelectItem v-for="m in availableModels" :key="m.model" :value="m.model">{{ m.label }}</SelectItem>
            </SelectContent>
          </Select>
        </div>
        <div class="space-y-3">
          <Label>Talkativeness</Label>
          <Slider v-model="talkativeness" :min="0" :max="1" :step="0.25" />
          <div class="flex justify-between text-xs text-muted-foreground px-0.5">
            <span v-for="level in TALKATIVENESS_LEVELS" :key="level.value">{{ level.label }}</span>
          </div>
        </div>
        <div class="space-y-3">
          <Label>Relevancy</Label>
          <Slider v-model="relevancy" :min="0" :max="1" :step="0.25" />
          <div class="flex justify-between text-xs text-muted-foreground px-0.5">
            <span v-for="level in RELEVANCY_LEVELS" :key="level.value">{{ level.label }}</span>
          </div>
        </div>
        <div class="space-y-3">
          <Label>Limits</Label>
          <div class="grid grid-cols-2 gap-3">
            <div class="space-y-1.5">
              <Label class="text-xs text-muted-foreground">Token limit per conversation</Label>
              <Input v-model="tokenLimit" type="number" placeholder="Unlimited" min="0" />
            </div>
            <div class="space-y-1.5">
              <Label class="text-xs text-muted-foreground">Message limit per conversation</Label>
              <Input v-model="messageLimit" type="number" placeholder="Unlimited" min="0" />
            </div>
          </div>
        </div>
        <div class="space-y-2">
          <div class="flex items-center justify-between">
            <Label for="raw-prompt">System Prompt</Label>
            <span class="text-xs text-muted-foreground">{{ rawPrompt.length }} chars</span>
          </div>
          <Textarea id="raw-prompt" v-model="rawPrompt" placeholder="Describe what this personality should do..." :rows="4" />
          <Button variant="outline" size="sm" :disabled="!canRefine || refining" @click="handleRefine">
            <Icon :icon="refining ? 'lucide:loader-2' : 'lucide:sparkles'" class="mr-1.5 h-3.5 w-3.5" :class="refining ? 'animate-spin' : ''" />
            {{ refining ? "Refining..." : "Refine with AI" }}
          </Button>
        </div>
        <div v-if="showRefined" class="space-y-2">
          <div class="flex items-center justify-between">
            <Label for="refined-prompt">Refined Prompt</Label>
            <span class="text-xs text-muted-foreground">{{ refinedPrompt.length }} chars</span>
          </div>
          <Textarea id="refined-prompt" v-model="refinedPrompt" placeholder="Refined system prompt will appear here..." :rows="5" />
        </div>
      </div>

      <DialogFooter class="gap-2 sm:gap-0">
        <Button variant="outline" @click="emit('update:open', false)">Cancel</Button>
        <Button :disabled="!canSave || saving" @click="handleSave">
          {{ saving ? "Saving..." : (isEdit ? "Save" : "Create") }}
        </Button>
      </DialogFooter>
    </DialogContent>
  </Dialog>
</template>
