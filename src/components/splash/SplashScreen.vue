<script setup lang="ts">
import { Card, CardContent } from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"
</script>

<template>
  <div class="flex h-screen w-screen items-center justify-center bg-background">
    <Card class="w-80 border-border/50">
      <CardContent class="flex flex-col items-center gap-6 pt-8 pb-8">
        <h1 class="text-2xl font-semibold tracking-tight text-foreground">
          Troop
        </h1>

        <div class="flex flex-col items-center gap-3">
          <div class="flex gap-1">
            <Skeleton class="h-2 w-2 rounded-full animate-pulse" />
            <Skeleton class="h-2 w-2 rounded-full animate-pulse [animation-delay:150ms]" />
            <Skeleton class="h-2 w-2 rounded-full animate-pulse [animation-delay:300ms]" />
          </div>
          <p class="text-sm text-muted-foreground">Starting up...</p>
        </div>
      </CardContent>
    </Card>
  </div>
</template>
