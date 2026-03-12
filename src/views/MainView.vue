<script setup lang="ts">
import { onMounted, ref, watch } from "vue"
import { useProjectStore } from "@/stores/projects"
import { usePersonalityStore } from "@/stores/personalities"
import SplitLayout from "@/components/layout/SplitLayout.vue"
import CreateProjectDialog from "@/components/project/CreateProjectDialog.vue"
import PersonalityList from "@/components/personality/PersonalityList.vue"
import PersonalityModal from "@/components/personality/PersonalityModal.vue"
import type { Personality } from "@/types/models"

const projectStore = useProjectStore()
const personalityStore = usePersonalityStore()
const showWelcome = ref(false)
const showModal = ref(false)
const editingPersonality = ref<Personality | null>(null)
const assignAfterCreate = ref(false)

onMounted(async () => {
  await projectStore.fetchAll()
  await personalityStore.fetchAll()
  // Show welcome dialog if no projects exist after fetch
  if (projectStore.projects.length === 0) {
    showWelcome.value = true
  }
})

// Re-fetch project personalities when current project changes
watch(() => projectStore.currentProjectId, (newId) => {
  if (newId) {
    personalityStore.fetchForProject(newId)
  }
})

function onFirstProjectCreated() {
  showWelcome.value = false
}

function openModal(personality: Personality | null, fromProjectView: boolean) {
  editingPersonality.value = personality ? { ...personality } : null
  assignAfterCreate.value = fromProjectView && !personality
  showModal.value = true
}

async function handleSaved(personality: Personality) {
  if (assignAfterCreate.value && projectStore.currentProjectId) {
    await personalityStore.assignToProject(projectStore.currentProjectId, personality.id)
  }
  assignAfterCreate.value = false
}
</script>

<template>
  <div class="h-full">
    <SplitLayout>
      <template #personality-list>
        <PersonalityList
          @open-modal="openModal"
        />
      </template>
    </SplitLayout>

    <!-- Create/Edit personality modal -->
    <PersonalityModal
      v-model:open="showModal"
      :editing-personality="editingPersonality"
      @saved="handleSaved"
    />

    <!-- First-launch welcome dialog -->
    <CreateProjectDialog
      v-model:open="showWelcome"
      :first-launch="true"
      @created="onFirstProjectCreated"
    />
  </div>
</template>
