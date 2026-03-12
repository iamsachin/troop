<script setup lang="ts">
import { ref, nextTick } from "vue"
import { Icon } from "@iconify/vue"
import { useProjectStore } from "@/stores/projects"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import {
  ContextMenu,
  ContextMenuContent,
  ContextMenuItem,
  ContextMenuTrigger,
} from "@/components/ui/context-menu"
import { Input } from "@/components/ui/input"
import CreateProjectDialog from "./CreateProjectDialog.vue"

const projectStore = useProjectStore()

const showCreateDialog = ref(false)
const renamingId = ref<string | null>(null)
const renameValue = ref("")
const renameInput = ref<InstanceType<typeof Input> | null>(null)

function startRename(id: string, currentName: string) {
  renamingId.value = id
  renameValue.value = currentName
  nextTick(() => {
    // Focus the input after it renders
    const el = document.querySelector("[data-rename-input]") as HTMLInputElement | null
    el?.focus()
    el?.select()
  })
}

async function commitRename() {
  if (renamingId.value && renameValue.value.trim()) {
    await projectStore.update(renamingId.value, renameValue.value.trim())
  }
  renamingId.value = null
}

async function handleDelete(id: string) {
  await projectStore.remove(id)
}

async function handleDuplicate(id: string) {
  const source = projectStore.projects.find((p) => p.id === id)
  if (source) {
    const project = await projectStore.create(`${source.name} (copy)`)
    await projectStore.switchTo(project.id)
  }
}
</script>

<template>
  <div class="px-2 pb-2">
    <DropdownMenu>
      <DropdownMenuTrigger as-child>
        <button
          class="flex w-full items-center justify-between rounded-md px-3 py-2 text-sm font-medium transition-colors hover:bg-sidebar-accent/50"
        >
          <span class="truncate">
            {{ projectStore.currentProject?.name ?? "No Project" }}
          </span>
          <Icon icon="lucide:chevron-down" class="ml-2 h-4 w-4 shrink-0 opacity-50" />
        </button>
      </DropdownMenuTrigger>

      <DropdownMenuContent align="start" class="w-56">
        <template v-for="project in projectStore.projects" :key="project.id">
          <!-- Context menu wraps each project item -->
          <ContextMenu>
            <ContextMenuTrigger as-child>
              <DropdownMenuItem
                :class="[
                  project.id === projectStore.currentProjectId
                    ? 'bg-accent'
                    : '',
                ]"
                @click="projectStore.switchTo(project.id)"
              >
                <template v-if="renamingId === project.id">
                  <Input
                    v-model="renameValue"
                    data-rename-input
                    class="h-6 text-xs"
                    @keydown.enter="commitRename"
                    @keydown.escape="renamingId = null"
                    @blur="commitRename"
                    @click.stop
                  />
                </template>
                <template v-else>
                  <Icon icon="lucide:folder" class="mr-2 h-4 w-4 opacity-60" />
                  <span class="truncate">{{ project.name }}</span>
                </template>
              </DropdownMenuItem>
            </ContextMenuTrigger>

            <ContextMenuContent>
              <ContextMenuItem @click="startRename(project.id, project.name)">
                <Icon icon="lucide:pencil" class="mr-2 h-4 w-4" />
                Rename
              </ContextMenuItem>
              <ContextMenuItem @click="handleDuplicate(project.id)">
                <Icon icon="lucide:copy" class="mr-2 h-4 w-4" />
                Duplicate
              </ContextMenuItem>
              <ContextMenuItem
                class="text-destructive"
                @click="handleDelete(project.id)"
              >
                <Icon icon="lucide:trash-2" class="mr-2 h-4 w-4" />
                Delete
              </ContextMenuItem>
            </ContextMenuContent>
          </ContextMenu>
        </template>

        <DropdownMenuSeparator />

        <DropdownMenuItem @click="showCreateDialog = true">
          <Icon icon="lucide:plus" class="mr-2 h-4 w-4" />
          New Project
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>

    <CreateProjectDialog
      v-model:open="showCreateDialog"
      @created="projectStore.switchTo($event.id)"
    />
  </div>
</template>
