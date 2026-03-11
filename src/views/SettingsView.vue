<script setup lang="ts">
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import ApiKeysTab from "@/components/settings/ApiKeysTab.vue"
import GeneralTab from "@/components/settings/GeneralTab.vue"
import AboutTab from "@/components/settings/AboutTab.vue"
import { useFirstLaunch } from "@/composables/useFirstLaunch"

const { isFirstLaunch } = useFirstLaunch()
</script>

<template>
  <div class="mx-auto max-w-2xl p-8">
    <h1 class="text-2xl font-semibold tracking-tight text-foreground">
      Settings
    </h1>
    <p class="mt-1 text-sm text-muted-foreground">
      Manage your API keys, preferences, and app configuration.
    </p>

    <!-- First launch welcome message -->
    <div
      v-if="isFirstLaunch"
      class="mt-6 rounded-lg border border-border bg-muted/30 p-4"
    >
      <p class="text-sm font-medium text-foreground">Welcome to Troop!</p>
      <p class="mt-1 text-sm text-muted-foreground">
        Add an API key to get started. You need at least one valid key to use the app.
      </p>
    </div>

    <Tabs default-value="api-keys" class="mt-8">
      <TabsList class="w-full justify-start">
        <TabsTrigger value="api-keys">API Keys</TabsTrigger>
        <TabsTrigger value="general">General</TabsTrigger>
        <TabsTrigger value="about">About</TabsTrigger>
      </TabsList>

      <TabsContent value="api-keys" class="mt-6">
        <ApiKeysTab :is-first-launch="isFirstLaunch" />
      </TabsContent>

      <TabsContent value="general" class="mt-6">
        <GeneralTab />
      </TabsContent>

      <TabsContent value="about" class="mt-6">
        <AboutTab />
      </TabsContent>
    </Tabs>
  </div>
</template>
