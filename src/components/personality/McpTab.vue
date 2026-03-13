<script setup lang="ts">
import { ref, computed, toRef } from "vue"
import { Icon } from "@iconify/vue"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Textarea } from "@/components/ui/textarea"
import { Label } from "@/components/ui/label"
import { Switch } from "@/components/ui/switch"
import { useMcp } from "@/composables/useMcp"
import { toast } from "vue-sonner"

const props = defineProps<{
  personalityId: string
}>()

const personalityIdRef = toRef(props, "personalityId")
const { servers, loading, addServer, updateServer, removeServer } = useMcp(personalityIdRef)

// Add form state
const showAddForm = ref(false)
const addName = ref("")
const addCommand = ref("")
const addArgs = ref("")
const addEnvPairs = ref<Array<{ key: string; value: string }>>([])
const adding = ref(false)

// JSON editing
const jsonEditMode = ref(false)
const jsonContent = ref("")

// Editing state
const editingId = ref<string | null>(null)
const editName = ref("")
const editCommand = ref("")
const editArgs = ref("")
const editEnvPairs = ref<Array<{ key: string; value: string }>>([])
const confirmingDeleteId = ref<string | null>(null)

function parseArgsString(argsStr: string): string[] {
  const trimmed = argsStr.trim()
  if (!trimmed) return []
  // Try JSON array first
  if (trimmed.startsWith("[")) {
    try { return JSON.parse(trimmed) } catch { /* fall through */ }
  }
  // Comma-separated
  return trimmed.split(",").map((a) => a.trim()).filter((a) => a)
}

function addEnvPair() {
  addEnvPairs.value.push({ key: "", value: "" })
}

function removeEnvPair(idx: number) {
  addEnvPairs.value.splice(idx, 1)
}

function addEditEnvPair() {
  editEnvPairs.value.push({ key: "", value: "" })
}

function removeEditEnvPair(idx: number) {
  editEnvPairs.value.splice(idx, 1)
}

function envPairsToRecord(pairs: Array<{ key: string; value: string }>): Record<string, string> {
  const record: Record<string, string> = {}
  for (const pair of pairs) {
    if (pair.key.trim()) record[pair.key.trim()] = pair.value
  }
  return record
}

async function handleAdd() {
  adding.value = true
  try {
    if (jsonEditMode.value && jsonContent.value.trim()) {
      // Replace smart/curly quotes with straight quotes (macOS auto-correct)
      const sanitized = jsonContent.value
        .replace(/[\u201C\u201D\u201E\u201F\u2033\u2036]/g, '"')
        .replace(/[\u2018\u2019\u201A\u201B\u2032\u2035]/g, "'")
      const parsed = JSON.parse(sanitized)
      if (!parsed.name || !parsed.command) {
        adding.value = false
        toast.error("JSON must include 'name' and 'command' fields")
        return
      }
      await addServer({
        name: parsed.name,
        command: parsed.command,
        args: parsed.args || [],
        env: parsed.env || {},
      })
    } else {
      if (!addName.value.trim() || !addCommand.value.trim()) {
        adding.value = false
        return
      }
      await addServer({
        name: addName.value.trim(),
        command: addCommand.value.trim(),
        args: parseArgsString(addArgs.value),
        env: envPairsToRecord(addEnvPairs.value),
      })
    }
    resetAddForm()
    toast.success("MCP server added")
  } catch (err) {
    toast.error("Failed to add MCP server")
    console.error(err)
  } finally {
    adding.value = false
  }
}

function resetAddForm() {
  showAddForm.value = false
  addName.value = ""
  addCommand.value = ""
  addArgs.value = ""
  addEnvPairs.value = []
  jsonContent.value = ""
  jsonEditMode.value = false
}

function startEdit(server: { id: string; name: string; command: string; args: string[]; env: Record<string, string> }) {
  editingId.value = server.id
  editName.value = server.name
  editCommand.value = server.command
  editArgs.value = server.args.join(", ")
  editEnvPairs.value = Object.entries(server.env).map(([key, value]) => ({ key, value }))
}

async function handleSaveEdit() {
  if (!editingId.value || !editName.value.trim() || !editCommand.value.trim()) return
  try {
    await updateServer(editingId.value, {
      name: editName.value.trim(),
      command: editCommand.value.trim(),
      args: parseArgsString(editArgs.value),
      env: envPairsToRecord(editEnvPairs.value),
    })
    editingId.value = null
    toast.success("MCP server updated")
  } catch (err) {
    toast.error("Failed to update MCP server")
    console.error(err)
  }
}

async function handleToggleEnabled(id: string, enabled: boolean) {
  try {
    await updateServer(id, { enabled })
  } catch (err) {
    toast.error("Failed to toggle MCP server")
    console.error(err)
  }
}

async function handleDelete(id: string) {
  if (confirmingDeleteId.value !== id) {
    confirmingDeleteId.value = id
    setTimeout(() => { confirmingDeleteId.value = null }, 3000)
    return
  }
  try {
    await removeServer(id)
    confirmingDeleteId.value = null
    toast.success("MCP server removed")
  } catch (err) {
    toast.error("Failed to remove MCP server")
    console.error(err)
  }
}

const jsonPlaceholder = computed(() => JSON.stringify({
  name: "my-server",
  command: "npx",
  args: ["-y", "@my/mcp-server"],
  env: { API_KEY: "..." },
}, null, 2))

function updateJsonFromForm() {
  jsonContent.value = JSON.stringify({
    name: addName.value || "server-name",
    command: addCommand.value || "npx",
    args: parseArgsString(addArgs.value),
    env: envPairsToRecord(addEnvPairs.value),
  }, null, 2)
}

function toggleJsonMode() {
  if (!jsonEditMode.value) {
    updateJsonFromForm()
  }
  jsonEditMode.value = !jsonEditMode.value
}
</script>

<template>
  <div class="space-y-4">
    <!-- Add Server button -->
    <Button
      variant="outline"
      size="sm"
      @click="showAddForm = !showAddForm"
    >
      <Icon :icon="showAddForm ? 'lucide:x' : 'lucide:plus'" class="mr-1.5 h-3.5 w-3.5" />
      {{ showAddForm ? "Cancel" : "Add Server" }}
    </Button>

    <!-- Add Server form -->
    <div v-if="showAddForm" class="space-y-3 rounded-lg border border-border bg-muted/30 p-3">
      <!-- JSON toggle -->
      <div class="flex items-center justify-end">
        <button
          class="text-xs text-muted-foreground underline-offset-2 hover:underline"
          @click="toggleJsonMode"
        >
          {{ jsonEditMode ? "Form View" : "Advanced: Edit JSON" }}
        </button>
      </div>

      <template v-if="jsonEditMode">
        <Textarea
          v-model="jsonContent"
          :placeholder="jsonPlaceholder"
          :rows="8"
          class="font-mono text-xs"
        />
      </template>

      <template v-else>
        <div class="space-y-1.5">
          <Label class="text-xs">Name</Label>
          <Input v-model="addName" placeholder="e.g. web-search" class="h-8 text-sm" />
        </div>
        <div class="space-y-1.5">
          <Label class="text-xs">Command</Label>
          <Input v-model="addCommand" placeholder="npx" class="h-8 text-sm" />
        </div>
        <div class="space-y-1.5">
          <Label class="text-xs">Args</Label>
          <Input v-model="addArgs" placeholder="-y, @modelcontextprotocol/server-everything" class="h-8 text-sm" />
          <p class="text-xs text-muted-foreground/70">Comma-separated or JSON array</p>
        </div>
        <!-- Env vars -->
        <div class="space-y-1.5">
          <div class="flex items-center justify-between">
            <Label class="text-xs">Environment Variables</Label>
            <Button variant="ghost" size="sm" class="h-6 text-xs" @click="addEnvPair">
              <Icon icon="lucide:plus" class="mr-1 h-3 w-3" /> Add
            </Button>
          </div>
          <div v-for="(pair, idx) in addEnvPairs" :key="idx" class="flex items-center gap-2">
            <Input v-model="pair.key" placeholder="KEY" class="h-7 text-xs" />
            <Input v-model="pair.value" placeholder="value" class="h-7 text-xs" />
            <Button variant="ghost" size="icon" class="h-7 w-7 shrink-0" @click="removeEnvPair(idx)">
              <Icon icon="lucide:x" class="h-3 w-3" />
            </Button>
          </div>
        </div>
      </template>

      <div class="flex justify-end gap-2">
        <Button variant="ghost" size="sm" @click="resetAddForm">Cancel</Button>
        <Button size="sm" :disabled="(!jsonEditMode && (!addName.trim() || !addCommand.trim())) || adding" @click="handleAdd">
          {{ adding ? "Adding..." : "Add Server" }}
        </Button>
      </div>
    </div>

    <!-- Loading state -->
    <div v-if="loading" class="flex items-center justify-center py-6">
      <Icon icon="lucide:loader-2" class="h-5 w-5 animate-spin text-muted-foreground" />
    </div>

    <!-- Server cards -->
    <div v-else-if="servers.length > 0" class="space-y-2">
      <div
        v-for="server in servers"
        :key="server.id"
        class="rounded-lg border border-border bg-card p-3"
      >
        <!-- Editing mode -->
        <template v-if="editingId === server.id">
          <div class="space-y-2">
            <div class="space-y-1.5">
              <Label class="text-xs">Name</Label>
              <Input v-model="editName" class="h-8 text-sm" />
            </div>
            <div class="space-y-1.5">
              <Label class="text-xs">Command</Label>
              <Input v-model="editCommand" class="h-8 text-sm" />
            </div>
            <div class="space-y-1.5">
              <Label class="text-xs">Args</Label>
              <Input v-model="editArgs" class="h-8 text-sm" />
            </div>
            <div class="space-y-1.5">
              <div class="flex items-center justify-between">
                <Label class="text-xs">Environment Variables</Label>
                <Button variant="ghost" size="sm" class="h-6 text-xs" @click="addEditEnvPair">
                  <Icon icon="lucide:plus" class="mr-1 h-3 w-3" /> Add
                </Button>
              </div>
              <div v-for="(pair, idx) in editEnvPairs" :key="idx" class="flex items-center gap-2">
                <Input v-model="pair.key" placeholder="KEY" class="h-7 text-xs" />
                <Input v-model="pair.value" placeholder="value" class="h-7 text-xs" />
                <Button variant="ghost" size="icon" class="h-7 w-7 shrink-0" @click="removeEditEnvPair(idx)">
                  <Icon icon="lucide:x" class="h-3 w-3" />
                </Button>
              </div>
            </div>
            <div class="flex justify-end gap-2">
              <Button variant="ghost" size="sm" @click="editingId = null">Cancel</Button>
              <Button size="sm" @click="handleSaveEdit">Save</Button>
            </div>
          </div>
        </template>

        <!-- View mode -->
        <template v-else>
          <div class="flex items-center justify-between">
            <div class="min-w-0 flex-1">
              <div class="flex items-center gap-2">
                <Icon icon="lucide:server" class="h-4 w-4 shrink-0 text-muted-foreground" />
                <span class="truncate text-sm font-medium text-foreground">{{ server.name }}</span>
              </div>
              <p class="mt-0.5 truncate text-xs text-muted-foreground">
                {{ server.command }} {{ server.args.join(" ") }}
              </p>
            </div>
            <div class="flex shrink-0 items-center gap-2">
              <Switch
                :checked="server.enabled"
                @update:checked="handleToggleEnabled(server.id, $event)"
              />
              <Button variant="ghost" size="icon" class="h-7 w-7" @click="startEdit(server)">
                <Icon icon="lucide:pencil" class="h-3.5 w-3.5" />
              </Button>
              <Button
                variant="ghost"
                size="icon"
                class="h-7 w-7"
                :class="confirmingDeleteId === server.id ? 'text-red-500 hover:text-red-600' : ''"
                @click="handleDelete(server.id)"
              >
                <Icon :icon="confirmingDeleteId === server.id ? 'lucide:check' : 'lucide:trash-2'" class="h-3.5 w-3.5" />
              </Button>
            </div>
          </div>
        </template>
      </div>
    </div>

    <!-- Empty state -->
    <div v-else class="flex flex-col items-center gap-2 py-6 text-center">
      <Icon icon="lucide:server" class="h-8 w-8 text-muted-foreground/40" />
      <p class="text-sm text-muted-foreground">No MCP servers configured</p>
      <p class="text-xs text-muted-foreground/70">Add MCP servers to give this personality access to external tools</p>
    </div>
  </div>
</template>
