<script setup lang="ts">
import { onMounted, ref } from "vue"
import { useProjectStore } from "@/stores/projects"
import SplitLayout from "@/components/layout/SplitLayout.vue"
import CreateProjectDialog from "@/components/project/CreateProjectDialog.vue"

const projectStore = useProjectStore()
const showWelcome = ref(false)

onMounted(async () => {
  await projectStore.fetchAll()
  // Show welcome dialog if no projects exist after fetch
  if (projectStore.projects.length === 0) {
    showWelcome.value = true
  }
})

function onFirstProjectCreated() {
  showWelcome.value = false
}
</script>

<template>
  <div class="h-full">
    <SplitLayout />

    <!-- First-launch welcome dialog -->
    <CreateProjectDialog
      v-model:open="showWelcome"
      :first-launch="true"
      @created="onFirstProjectCreated"
    />
  </div>
</template>
