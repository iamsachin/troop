<script setup lang="ts">
import { ref, watch } from "vue"
import { useProjectStore } from "@/stores/projects"
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
} from "@/components/ui/dialog"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import type { Project } from "@/types/models"

const props = defineProps<{
  open: boolean
  firstLaunch?: boolean
}>()

const emit = defineEmits<{
  "update:open": [value: boolean]
  created: [project: Project]
}>()

const projectStore = useProjectStore()
const projectName = ref("")
const creating = ref(false)

watch(
  () => props.open,
  (isOpen) => {
    if (isOpen) projectName.value = ""
  },
)

async function handleCreate() {
  if (!projectName.value.trim() || creating.value) return
  creating.value = true
  try {
    const project = await projectStore.create(projectName.value.trim())
    try {
      await projectStore.switchTo(project.id)
    } catch (e) {
      console.error("Failed to switch to new project:", e)
    }
    emit("created", project)
    emit("update:open", false)
  } finally {
    creating.value = false
  }
}
</script>

<template>
  <Dialog :open="open" @update:open="emit('update:open', $event)">
    <DialogContent class="sm:max-w-md">
      <DialogHeader>
        <DialogTitle>
          {{ firstLaunch ? "Create your first project" : "Create Project" }}
        </DialogTitle>
        <DialogDescription>
          {{
            firstLaunch
              ? "Get started by creating a project to organize your AI personalities."
              : "Create a new project to organize personalities."
          }}
        </DialogDescription>
      </DialogHeader>

      <form @submit.prevent="handleCreate" class="space-y-4">
        <Input
          v-model="projectName"
          placeholder="Project name"
          autofocus
          :disabled="creating"
        />

        <DialogFooter>
          <Button
            type="submit"
            :disabled="!projectName.trim() || creating"
          >
            {{ creating ? "Creating..." : "Create" }}
          </Button>
        </DialogFooter>
      </form>
    </DialogContent>
  </Dialog>
</template>
