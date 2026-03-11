<script setup lang="ts">
import { Card, CardContent, CardFooter } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Icon } from "@iconify/vue"

defineProps<{
  errorMessage: string
}>()

const emit = defineEmits<{
  retry: []
  viewLogs: []
}>()
</script>

<template>
  <div class="flex h-screen w-screen items-center justify-center bg-background">
    <Card class="w-96 border-border/50">
      <CardContent class="flex flex-col items-center gap-4 pt-8 pb-4">
        <div class="flex h-12 w-12 items-center justify-center rounded-full bg-destructive/10">
          <Icon icon="lucide:alert-triangle" class="h-6 w-6 text-destructive" />
        </div>

        <h2 class="text-lg font-semibold text-foreground">
          Something went wrong
        </h2>

        <p class="text-center text-sm text-muted-foreground">
          {{ errorMessage }}
        </p>
      </CardContent>

      <CardFooter class="flex justify-center gap-3 pb-8">
        <Button variant="outline" size="sm" @click="emit('viewLogs')">
          <Icon icon="lucide:file-text" class="mr-2 h-4 w-4" />
          View Logs
        </Button>
        <Button size="sm" @click="emit('retry')">
          <Icon icon="lucide:refresh-cw" class="mr-2 h-4 w-4" />
          Retry
        </Button>
      </CardFooter>
    </Card>
  </div>
</template>
