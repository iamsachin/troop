<script setup lang="ts">
import { ref, computed, onMounted, watch } from "vue"
import { Icon } from "@iconify/vue"
import { Button } from "@/components/ui/button"
import { ScrollArea } from "@/components/ui/scroll-area"
import { usePersonalityStore } from "@/stores/personalities"
import { useProjectStore } from "@/stores/projects"
import { useConversationStore } from "@/stores/conversations"
import { useOrchestrationStore } from "@/stores/orchestration"
import type { Personality } from "@/types/models"
import PersonalityCard from "./PersonalityCard.vue"

const personalityStore = usePersonalityStore()
const projectStore = useProjectStore()
const conversationStore = useConversationStore()
const orchestrationStore = useOrchestrationStore()

const view = ref<"project" | "library">("project")
const projectPersonalities = ref<Personality[]>([])
/** Track enabled state per personality ID from project_personalities join */
const enabledMap = ref<Map<string, boolean>>(new Map())

const statusPriority: Record<string, number> = {
  streaming: 0,
  evaluating: 1,
  done: 2,
  error: 3,
  limit_reached: 4,
  idle: 5,
}

const displayedPersonalities = computed(() => {
  if (view.value === "library") return personalityStore.libraryPersonalities
  return [...projectPersonalities.value].sort((a, b) => {
    const sa = statusPriority[orchestrationStore.getStatus(a.id)] ?? 5
    const sb = statusPriority[orchestrationStore.getStatus(b.id)] ?? 5
    return sa - sb
  })
})

async function loadProjectPersonalities() {
  if (projectStore.currentProjectId) {
    const result = await personalityStore.fetchForProject(
      projectStore.currentProjectId
    )
    projectPersonalities.value = result
    // Build enabled map from the response (enabled comes as 0/1 integer from backend)
    const newMap = new Map<string, boolean>()
    for (const p of result) {
      // The response includes 'enabled' field from the join -- cast via any
      const raw = p as any
      newMap.set(p.id, raw.enabled === 1 || raw.enabled === true)
    }
    enabledMap.value = newMap
  } else {
    projectPersonalities.value = []
    enabledMap.value = new Map()
  }
}

function isAssignedToProject(personalityId: string): boolean {
  return projectPersonalities.value.some(p => p.id === personalityId)
}

async function handleAssign(personalityId: string) {
  if (!projectStore.currentProjectId) return
  const ok = await personalityStore.assignToProject(projectStore.currentProjectId, personalityId)
  if (ok) await loadProjectPersonalities()
}

async function handleToggle(personalityId: string, enabled: boolean) {
  if (!projectStore.currentProjectId) return
  await personalityStore.toggleEnabled(projectStore.currentProjectId, personalityId, enabled)
  // Update local enabled map immediately
  const newMap = new Map(enabledMap.value)
  newMap.set(personalityId, enabled)
  enabledMap.value = newMap
}

function handleSelect(personality: Personality) {
  personalityStore.select(personality.id)
}

async function handleDuplicate(personality: Personality) {
  await personalityStore.create({
    name: `${personality.name} (copy)`,
    avatar_color: personality.avatar_color,
    system_prompt_raw: personality.system_prompt_raw,
    system_prompt_refined: personality.system_prompt_refined,
    provider: personality.provider,
    model: personality.model,
    talkativeness: personality.talkativeness,
    sensitivity: personality.sensitivity,
    token_limit: personality.token_limit,
    message_limit: personality.message_limit,
  })
}

const emit = defineEmits<{
  "open-modal": [personality: Personality | null, fromProjectView: boolean]
  "delete-personality": [personality: Personality]
}>()

onMounted(async () => {
  await personalityStore.fetchAll()
  await loadProjectPersonalities()
})

// Reload project personalities when current project changes
watch(() => projectStore.currentProjectId, () => {
  loadProjectPersonalities()
})
</script>

<template>
  <div class="flex h-full flex-col">
    <!-- Header with toggle and create button -->
    <div class="flex items-center justify-between border-b px-3 py-2">
      <div class="flex gap-1">
        <button
          class="rounded-md px-2.5 py-1 text-xs font-medium transition-colors"
          :class="view === 'project'
            ? 'bg-accent text-accent-foreground'
            : 'text-muted-foreground hover:text-foreground'"
          @click="view = 'project'"
        >
          Project
        </button>
        <button
          class="rounded-md px-2.5 py-1 text-xs font-medium transition-colors"
          :class="view === 'library'
            ? 'bg-accent text-accent-foreground'
            : 'text-muted-foreground hover:text-foreground'"
          @click="view = 'library'"
        >
          Library
        </button>
      </div>
      <Button variant="ghost" size="sm" class="h-7 px-2 text-xs" @click="emit('open-modal', null, view === 'project')">
        <Icon icon="lucide:plus" class="mr-1 h-3.5 w-3.5" />
        New
      </Button>
    </div>

    <!-- Personality list -->
    <ScrollArea class="flex-1">
      <div class="space-y-0.5 p-2">
        <!-- Empty state -->
        <div
          v-if="displayedPersonalities.length === 0 && !personalityStore.loading"
          class="flex flex-col items-center gap-3 py-8 text-center text-muted-foreground"
        >
          <Icon icon="lucide:bot" class="h-8 w-8 opacity-40" />
          <template v-if="view === 'project'">
            <p class="text-sm">No personalities in this project</p>
            <Button variant="outline" size="sm" @click="view = 'library'">
              <Icon icon="lucide:library" class="mr-1.5 h-3.5 w-3.5" />
              Browse Library
            </Button>
          </template>
          <template v-else>
            <p class="text-sm">No personalities yet</p>
            <Button variant="outline" size="sm" @click="emit('open-modal', null, false)">
              <Icon icon="lucide:plus" class="mr-1.5 h-3.5 w-3.5" />
              Create First Personality
            </Button>
          </template>
        </div>

        <!-- Cards -->
        <div v-for="personality in displayedPersonalities" :key="personality.id" class="relative">
          <PersonalityCard
            :personality="personality"
            :selected="personalityStore.selectedId === personality.id"
            :project-view="view === 'project'"
            :enabled="enabledMap.get(personality.id) ?? true"
            :conversation-id="conversationStore.currentId"
            @select="handleSelect(personality)"
            @edit="emit('open-modal', personality, false)"
            @delete="emit('delete-personality', personality)"
            @duplicate="handleDuplicate(personality)"
            @toggle="handleToggle(personality.id, $event)"
          />
          <!-- Assign button in library view when in project context -->
          <button
            v-if="view === 'library' && projectStore.currentProjectId && !isAssignedToProject(personality.id)"
            class="absolute right-2 top-1/2 -translate-y-1/2 rounded-md bg-primary/10 p-1 text-primary hover:bg-primary/20 transition-colors"
            title="Add to project"
            @click.stop="handleAssign(personality.id)"
          >
            <Icon icon="lucide:plus" class="h-3.5 w-3.5" />
          </button>
          <!-- Already assigned indicator -->
          <span
            v-if="view === 'library' && projectStore.currentProjectId && isAssignedToProject(personality.id)"
            class="absolute right-2 top-1/2 -translate-y-1/2 text-[10px] text-muted-foreground"
          >
            Added
          </span>
        </div>
      </div>
    </ScrollArea>
  </div>
</template>
