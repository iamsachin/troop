<script setup lang="ts">
import { onMounted, ref, watch } from "vue"
import { useProjectStore } from "@/stores/projects"
import { usePersonalityStore } from "@/stores/personalities"
import SplitLayout from "@/components/layout/SplitLayout.vue"
import CreateProjectDialog from "@/components/project/CreateProjectDialog.vue"
import PersonalityList from "@/components/personality/PersonalityList.vue"
import PersonalityDetail from "@/components/personality/PersonalityDetail.vue"
import PersonalityModal from "@/components/personality/PersonalityModal.vue"
import type { Personality } from "@/types/models"

const projectStore = useProjectStore()
const personalityStore = usePersonalityStore()
const showWelcome = ref(false)
const showModal = ref(false)
const editingPersonality = ref<Personality | null>(null)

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

function openModal(personality: Personality | null) {
  editingPersonality.value = personality ? { ...personality } : null
  showModal.value = true
}

function handleDeleteRequest(personality: Personality) {
  // Select the personality so the detail panel shows it and can confirm delete
  personalityStore.select(personality.id)
}
</script>

<template>
  <div class="h-full">
    <SplitLayout>
      <template #personality-list>
        <PersonalityList
          @open-modal="openModal"
          @delete-personality="handleDeleteRequest"
        />
      </template>
      <template #personality-detail>
        <PersonalityDetail @edit="openModal" />
      </template>
    </SplitLayout>

    <!-- Create/Edit personality modal -->
    <PersonalityModal
      v-model:open="showModal"
      :editing-personality="editingPersonality"
    />

    <!-- First-launch welcome dialog -->
    <CreateProjectDialog
      v-model:open="showWelcome"
      :first-launch="true"
      @created="onFirstProjectCreated"
    />
  </div>
</template>
