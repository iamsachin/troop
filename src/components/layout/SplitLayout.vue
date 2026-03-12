<script setup lang="ts">
import { Icon } from "@iconify/vue"
import {
  ResizableHandle,
  ResizablePanel,
  ResizablePanelGroup,
} from "@/components/ui/resizable"
</script>

<template>
  <ResizablePanelGroup
    direction="horizontal"
    auto-save-id="troop-split-layout"
    class="h-full"
  >
    <!-- Personality column -->
    <ResizablePanel :default-size="30" :min-size="20" :max-size="50">
      <ResizablePanelGroup
        direction="vertical"
        auto-save-id="troop-personality-split"
        class="h-full"
      >
        <!-- Personality list slot -->
        <ResizablePanel :default-size="60" :min-size="30">
          <div class="flex h-full flex-col">
            <slot name="personality-list">
              <div class="flex h-full items-center justify-center text-sm text-muted-foreground">
                Personality list
              </div>
            </slot>
          </div>
        </ResizablePanel>

        <ResizableHandle />

        <!-- Personality detail slot -->
        <ResizablePanel :default-size="40" :min-size="20">
          <div class="flex h-full flex-col">
            <slot name="personality-detail">
              <div class="flex h-full items-center justify-center text-sm text-muted-foreground">
                Detail panel
              </div>
            </slot>
          </div>
        </ResizablePanel>
      </ResizablePanelGroup>
    </ResizablePanel>

    <ResizableHandle />

    <!-- Chat area -->
    <ResizablePanel :default-size="70">
      <slot name="chat">
        <div class="flex h-full flex-col items-center justify-center gap-3 text-muted-foreground">
          <Icon icon="lucide:message-square-plus" class="h-12 w-12 opacity-40" />
          <p class="text-sm">Select a personality and start chatting</p>
        </div>
      </slot>
    </ResizablePanel>
  </ResizablePanelGroup>
</template>
