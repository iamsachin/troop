import { onMounted, onUnmounted, ref } from "vue"

export interface ShortcutHandlers {
  onCommandPalette: () => void
  onNewConversation: () => void
  onExport: () => void
  onDeleteConversation: () => void
}

/**
 * Registers global keyboard shortcuts with focus guards.
 * Shortcuts do NOT fire when the user is typing in input/textarea/contenteditable,
 * except for Escape which always fires.
 */
export function useKeyboardShortcuts(handlers: ShortcutHandlers) {
  const isMac = ref(
    typeof navigator !== "undefined" && /Mac|iPod|iPhone|iPad/.test(navigator.platform),
  )

  function isTyping(): boolean {
    const el = document.activeElement
    if (!el) return false
    const tag = el.tagName
    if (tag === "INPUT" || tag === "TEXTAREA") return true
    if ((el as HTMLElement).isContentEditable) return true
    return false
  }

  function handleKeyDown(e: KeyboardEvent) {
    const mod = isMac.value ? e.metaKey : e.ctrlKey

    // Escape always fires (no focus guard)
    if (e.key === "Escape") {
      // Let the command palette dialog handle its own close via reka-ui
      return
    }

    // Cmd/Ctrl+K - Command palette
    if (mod && e.key === "k") {
      e.preventDefault()
      if (!isTyping()) {
        handlers.onCommandPalette()
      }
      return
    }

    // Cmd/Ctrl+N - New conversation
    if (mod && e.key === "n") {
      e.preventDefault()
      if (!isTyping()) {
        handlers.onNewConversation()
      }
      return
    }

    // Cmd/Ctrl+E - Export
    if (mod && e.key === "e") {
      e.preventDefault()
      if (!isTyping()) {
        handlers.onExport()
      }
      return
    }

    // Cmd/Ctrl+Shift+Backspace - Delete conversation
    if (mod && e.shiftKey && e.key === "Backspace") {
      e.preventDefault()
      if (!isTyping()) {
        handlers.onDeleteConversation()
      }
      return
    }
  }

  onMounted(() => {
    window.addEventListener("keydown", handleKeyDown, { capture: true })
  })

  onUnmounted(() => {
    window.removeEventListener("keydown", handleKeyDown, { capture: true })
  })

  return { isMac }
}
