<script setup lang="ts">
import { ref, computed, watch, onMounted, onBeforeUnmount, nextTick } from "vue"
import { useMarkdown } from "@/composables/useMarkdown"

const props = withDefaults(defineProps<{
  content: string
  streaming?: boolean
}>(), {
  streaming: false,
})

const { render } = useMarkdown()
const containerRef = ref<HTMLElement | null>(null)

// Debounce timer for streaming renders
let debounceTimer: ReturnType<typeof setTimeout> | null = null
const debouncedContent = ref("")

// Rendered HTML output
const renderedHtml = computed(() => {
  const source = props.streaming ? debouncedContent.value : props.content
  return render(source, props.streaming)
})

// Debounce content updates during streaming to avoid DOM thrashing
watch(
  () => props.content,
  (newContent) => {
    if (!props.streaming) {
      debouncedContent.value = newContent
      return
    }

    if (debounceTimer) clearTimeout(debounceTimer)
    debounceTimer = setTimeout(() => {
      debouncedContent.value = newContent
    }, 50)
  },
  { immediate: true },
)

// Event delegation for copy buttons
function handleClick(event: MouseEvent) {
  const target = event.target as HTMLElement
  if (!target.classList.contains("code-copy-btn")) return

  const code = target.getAttribute("data-code")
  if (!code) return

  navigator.clipboard.writeText(code).then(() => {
    target.textContent = "Copied!"
    target.classList.add("copied")
    setTimeout(() => {
      target.textContent = "Copy"
      target.classList.remove("copied")
    }, 2000)
  })
}

// Initialize mermaid diagrams after render
async function initMermaid() {
  const el = containerRef.value
  if (!el) return

  const mermaidDivs = el.querySelectorAll(".mermaid:not([data-processed])")
  if (mermaidDivs.length === 0) return

  try {
    const mermaid = (await import("mermaid")).default
    mermaid.initialize({
      startOnLoad: false,
      theme: "dark",
      securityLevel: "loose",
    })
    await mermaid.run({ nodes: mermaidDivs as unknown as ArrayLike<HTMLElement> })
  } catch {
    // Mermaid rendering can fail on partial/invalid diagrams during streaming
  }
}

// Re-init mermaid when content changes (only when not streaming)
watch(renderedHtml, async () => {
  if (props.streaming) return
  await nextTick()
  initMermaid()
})

onMounted(() => {
  containerRef.value?.addEventListener("click", handleClick)
  initMermaid()
})

onBeforeUnmount(() => {
  containerRef.value?.removeEventListener("click", handleClick)
  if (debounceTimer) clearTimeout(debounceTimer)
})
</script>

<template>
  <div
    ref="containerRef"
    class="markdown-body"
    v-html="renderedHtml"
  />
</template>

<style scoped>
.markdown-body {
  line-height: 1.6;
  word-wrap: break-word;
  overflow-wrap: break-word;
}

.markdown-body :deep(p) {
  margin: 0.5em 0;
}

.markdown-body :deep(h1),
.markdown-body :deep(h2),
.markdown-body :deep(h3),
.markdown-body :deep(h4),
.markdown-body :deep(h5),
.markdown-body :deep(h6) {
  margin-top: 1em;
  margin-bottom: 0.5em;
  font-weight: 600;
}

.markdown-body :deep(ul),
.markdown-body :deep(ol) {
  margin: 0.5em 0;
  padding-left: 1.5em;
}

.markdown-body :deep(blockquote) {
  border-left: 3px solid var(--border, #3f3f46);
  margin: 0.5em 0;
  padding: 0.25em 1em;
  color: var(--muted-foreground, #a1a1aa);
}

.markdown-body :deep(code) {
  font-family: "SF Mono", "Fira Code", "JetBrains Mono", monospace;
  font-size: 0.875em;
}

.markdown-body :deep(:not(pre) > code) {
  background: var(--muted, #27272a);
  padding: 0.15em 0.4em;
  border-radius: 4px;
}

.markdown-body :deep(.code-block-wrapper) {
  position: relative;
  margin: 0.75em 0;
  border-radius: 8px;
  overflow: hidden;
  background: #1e1e2e;
}

.markdown-body :deep(.code-block-wrapper pre) {
  margin: 0;
  padding: 1em;
  overflow-x: auto;
  background: transparent !important;
}

.markdown-body :deep(.code-lang-label) {
  position: absolute;
  top: 0.4em;
  right: 4.5em;
  font-size: 0.7em;
  color: #71717a;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  user-select: none;
  pointer-events: none;
}

.markdown-body :deep(.code-copy-btn) {
  position: absolute;
  top: 0.35em;
  right: 0.5em;
  font-size: 0.75em;
  padding: 0.2em 0.6em;
  border: 1px solid #3f3f46;
  border-radius: 4px;
  background: #27272a;
  color: #a1a1aa;
  cursor: pointer;
  transition: all 0.15s ease;
}

.markdown-body :deep(.code-copy-btn:hover) {
  background: #3f3f46;
  color: #e4e4e7;
}

.markdown-body :deep(.code-copy-btn.copied) {
  color: #22c55e;
  border-color: #22c55e;
}

.markdown-body :deep(table) {
  border-collapse: collapse;
  margin: 0.75em 0;
  width: 100%;
}

.markdown-body :deep(th),
.markdown-body :deep(td) {
  border: 1px solid var(--border, #3f3f46);
  padding: 0.4em 0.8em;
  text-align: left;
}

.markdown-body :deep(th) {
  background: var(--muted, #27272a);
  font-weight: 600;
}

.markdown-body :deep(a) {
  color: #60a5fa;
  text-decoration: none;
}

.markdown-body :deep(a:hover) {
  text-decoration: underline;
}

.markdown-body :deep(hr) {
  border: none;
  border-top: 1px solid var(--border, #3f3f46);
  margin: 1em 0;
}

.markdown-body :deep(.mermaid) {
  margin: 0.75em 0;
  text-align: center;
}

/* KaTeX styles */
.markdown-body :deep(.katex-display) {
  margin: 0.75em 0;
  overflow-x: auto;
  overflow-y: hidden;
}

.markdown-body :deep(.katex) {
  font-size: 1.1em;
}
</style>
