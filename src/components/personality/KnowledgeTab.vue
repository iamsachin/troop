<script setup lang="ts">
import { ref, computed, toRef } from "vue"
import { Icon } from "@iconify/vue"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Textarea } from "@/components/ui/textarea"
import { Label } from "@/components/ui/label"
import KnowledgeCard from "@/components/personality/KnowledgeCard.vue"
import { useKnowledge } from "@/composables/useKnowledge"
import { toast } from "vue-sonner"

const props = defineProps<{
  personalityId: string
}>()

const personalityIdRef = toRef(props, "personalityId")
const { attachments, loading, addText, addUrl, addFile, removeAttachment, refreshAttachment } = useKnowledge(personalityIdRef)

// Add modes
const addMode = ref<"none" | "text" | "url">("none")
const textName = ref("")
const textContent = ref("")
const urlInput = ref("")
const adding = ref(false)

const attachmentCount = computed(() => attachments.value.length)
const totalSize = computed(() => {
  const total = attachments.value.reduce((sum, a) => sum + a.content_size, 0)
  if (total > 1000) return `${(total / 1000).toFixed(1)}k chars`
  return `${total} chars`
})

async function handleAddText() {
  if (!textName.value.trim() || !textContent.value.trim()) return
  adding.value = true
  try {
    await addText(textName.value.trim(), textContent.value.trim())
    textName.value = ""
    textContent.value = ""
    addMode.value = "none"
    toast.success("Text attachment added")
  } catch (err) {
    toast.error("Failed to add text attachment")
    console.error(err)
  } finally {
    adding.value = false
  }
}

async function handleAddUrl() {
  if (!urlInput.value.trim()) return
  adding.value = true
  try {
    await addUrl(urlInput.value.trim())
    urlInput.value = ""
    addMode.value = "none"
    toast.success("URL attachment added")
  } catch (err) {
    toast.error("Failed to add URL attachment")
    console.error(err)
  } finally {
    adding.value = false
  }
}

async function handleAddFile() {
  try {
    const { open } = await import("@tauri-apps/plugin-dialog")
    const selected = await open({
      multiple: false,
      filters: [{ name: "Documents", extensions: ["txt", "md", "pdf", "json", "csv", "html", "xml", "yaml", "yml", "toml"] }],
    })
    if (!selected) return

    const filePath = typeof selected === "string" ? selected : selected.path
    const fileName = filePath.split("/").pop() ?? filePath.split("\\").pop() ?? "file"

    adding.value = true
    await addFile(filePath, fileName)
    toast.success("File attachment added")
  } catch (err) {
    toast.error("Failed to add file attachment")
    console.error(err)
  } finally {
    adding.value = false
  }
}

async function handleDelete(id: string) {
  try {
    await removeAttachment(id)
    toast.success("Attachment removed")
  } catch (err) {
    toast.error("Failed to remove attachment")
    console.error(err)
  }
}

async function handleRefresh(id: string) {
  try {
    await refreshAttachment(id)
    toast.success("Attachment refreshed")
  } catch (err) {
    toast.error("Failed to refresh attachment")
    console.error(err)
  }
}
</script>

<template>
  <div class="space-y-4">
    <!-- Header with count -->
    <div class="flex items-center justify-between">
      <p class="text-sm text-muted-foreground">
        {{ attachmentCount }}/10 attachments
        <span v-if="attachmentCount > 0" class="ml-1">({{ totalSize }})</span>
      </p>
    </div>

    <!-- Add buttons -->
    <div class="flex flex-wrap gap-2">
      <Button
        variant="outline"
        size="sm"
        :disabled="attachmentCount >= 10"
        @click="addMode = addMode === 'text' ? 'none' : 'text'"
      >
        <Icon icon="lucide:text" class="mr-1.5 h-3.5 w-3.5" />
        Add Text
      </Button>
      <Button
        variant="outline"
        size="sm"
        :disabled="attachmentCount >= 10"
        @click="addMode = addMode === 'url' ? 'none' : 'url'"
      >
        <Icon icon="lucide:link" class="mr-1.5 h-3.5 w-3.5" />
        Add URL
      </Button>
      <Button
        variant="outline"
        size="sm"
        :disabled="attachmentCount >= 10"
        @click="handleAddFile"
      >
        <Icon icon="lucide:file-plus" class="mr-1.5 h-3.5 w-3.5" />
        Add File
      </Button>
    </div>

    <!-- Add Text inline form -->
    <div v-if="addMode === 'text'" class="space-y-2 rounded-lg border border-border bg-muted/30 p-3">
      <div class="space-y-1.5">
        <Label class="text-xs">Name</Label>
        <Input v-model="textName" placeholder="e.g. Company Style Guide" class="h-8 text-sm" />
      </div>
      <div class="space-y-1.5">
        <Label class="text-xs">Content</Label>
        <Textarea v-model="textContent" placeholder="Paste text content here..." :rows="4" class="text-sm" />
      </div>
      <div class="flex justify-end gap-2">
        <Button variant="ghost" size="sm" @click="addMode = 'none'">Cancel</Button>
        <Button size="sm" :disabled="!textName.trim() || !textContent.trim() || adding" @click="handleAddText">
          {{ adding ? "Adding..." : "Save" }}
        </Button>
      </div>
    </div>

    <!-- Add URL inline form -->
    <div v-if="addMode === 'url'" class="space-y-2 rounded-lg border border-border bg-muted/30 p-3">
      <div class="space-y-1.5">
        <Label class="text-xs">URL</Label>
        <Input v-model="urlInput" placeholder="https://example.com/docs" class="h-8 text-sm" />
      </div>
      <div class="flex justify-end gap-2">
        <Button variant="ghost" size="sm" @click="addMode = 'none'">Cancel</Button>
        <Button size="sm" :disabled="!urlInput.trim() || adding" @click="handleAddUrl">
          {{ adding ? "Fetching..." : "Add" }}
        </Button>
      </div>
    </div>

    <!-- Loading state -->
    <div v-if="loading" class="flex items-center justify-center py-6">
      <Icon icon="lucide:loader-2" class="h-5 w-5 animate-spin text-muted-foreground" />
    </div>

    <!-- Attachment cards -->
    <div v-else-if="attachments.length > 0" class="space-y-2">
      <KnowledgeCard
        v-for="attachment in attachments"
        :key="attachment.id"
        :attachment="attachment"
        @delete="handleDelete"
        @refresh="handleRefresh"
      />
    </div>

    <!-- Empty state -->
    <div v-else class="flex flex-col items-center gap-2 py-6 text-center">
      <Icon icon="lucide:book-open" class="h-8 w-8 text-muted-foreground/40" />
      <p class="text-sm text-muted-foreground">No knowledge attached yet</p>
      <p class="text-xs text-muted-foreground/70">Add text, URLs, or files to give this personality extra context</p>
    </div>
  </div>
</template>
