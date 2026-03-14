import { ref } from "vue"
import type { Personality } from "@/types/models"

export interface MentionSegment {
  type: "text" | "mention"
  content: string
  personalityId?: string
}

export function useMention() {
  const isPopupOpen = ref(false)
  const query = ref("")
  const mentionStartPos = ref(-1)
  const selectedIndex = ref(0)
  // Track inserted mentions: maps display text "@Name" position ranges to personality IDs
  const mentionMap = ref<Map<string, string>>(new Map()) // name -> id

  /**
   * Detect whether the user is typing an @mention at the cursor position.
   * Opens the popup if '@' is found at start or after whitespace with no space after it.
   */
  function detectMention(text: string, cursorPos: number): void {
    // Scan backwards from cursor to find '@'
    let i = cursorPos - 1
    while (i >= 0) {
      const ch = text[i]
      if (ch === "@") {
        // '@' must be at start or preceded by whitespace
        if (i === 0 || /\s/.test(text[i - 1])) {
          const fragment = text.slice(i + 1, cursorPos)
          // No spaces allowed in the query (mention is one word at a time)
          if (!/\s/.test(fragment)) {
            isPopupOpen.value = true
            query.value = fragment
            mentionStartPos.value = i
            selectedIndex.value = 0
            return
          }
        }
        break
      }
      if (/\s/.test(ch)) {
        break
      }
      i--
    }
    // No active mention
    isPopupOpen.value = false
    query.value = ""
    mentionStartPos.value = -1
  }

  /**
   * Insert a personality mention into the text, replacing the @query.
   * Returns the new text and cursor position.
   */
  function insertMention(
    text: string,
    cursorPos: number,
    personality: Personality,
  ): { newText: string; newCursorPos: number } {
    const start = mentionStartPos.value
    if (start < 0) return { newText: text, newCursorPos: cursorPos }

    const mention = `@${personality.name} `
    const before = text.slice(0, start)
    const after = text.slice(cursorPos)
    const newText = before + mention + after
    const newCursorPos = before.length + mention.length

    // Track this mention for reconstruction on send
    mentionMap.value.set(personality.name, personality.id)

    closePopup()
    return { newText, newCursorPos }
  }

  /**
   * Insert the @all mention into the text.
   */
  function insertAllMention(
    text: string,
    cursorPos: number,
  ): { newText: string; newCursorPos: number } {
    const start = mentionStartPos.value
    if (start < 0) return { newText: text, newCursorPos: cursorPos }

    const mention = `@all `
    const before = text.slice(0, start)
    const after = text.slice(cursorPos)
    const newText = before + mention + after
    const newCursorPos = before.length + mention.length

    // Track @all mention
    mentionMap.value.set("all", "all")

    closePopup()
    return { newText, newCursorPos }
  }

  /**
   * Reconstruct display text "@Name" back to parseable "@[Name](id)" format before sending.
   * Uses the mentionMap built during insertMention calls.
   */
  function reconstructMentions(text: string): string {
    let result = text
    for (const [name, id] of mentionMap.value.entries()) {
      // Replace @Name (word boundary) with @[Name](id)
      const pattern = new RegExp(`@${name.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}(?=\\s|$)`, "g")
      result = result.replace(pattern, `@[${name}](${id})`)
    }
    return result
  }

  /**
   * Clear tracked mentions (call after sending).
   */
  function clearMentions(): void {
    mentionMap.value.clear()
  }

  /**
   * Parse mention syntax from raw text.
   * Returns the list of mentioned personality IDs and a display-friendly version of the text.
   */
  function parseMentions(text: string): { mentionedIds: string[]; displayText: string } {
    const mentionedIds: string[] = []
    const displayText = text.replace(/@\[([^\]]+)\]\(([^)]+)\)/g, (_match, name, id) => {
      mentionedIds.push(id)
      return `@${name}`
    })
    return { mentionedIds, displayText }
  }

  /**
   * Split message text into segments for rendering: plain text and mention chips.
   */
  function getMentionSegments(text: string): MentionSegment[] {
    const segments: MentionSegment[] = []
    const regex = /@\[([^\]]+)\]\(([^)]+)\)/g
    let lastIndex = 0
    let match: RegExpExecArray | null

    while ((match = regex.exec(text)) !== null) {
      // Add text before this mention
      if (match.index > lastIndex) {
        segments.push({
          type: "text",
          content: text.slice(lastIndex, match.index),
        })
      }
      // Add mention segment
      segments.push({
        type: "mention",
        content: match[1], // personality name
        personalityId: match[2], // personality id
      })
      lastIndex = regex.lastIndex
    }

    // Add remaining text
    if (lastIndex < text.length) {
      segments.push({
        type: "text",
        content: text.slice(lastIndex),
      })
    }

    return segments
  }

  /**
   * Handle keyboard events when the popup is open.
   * Returns true if the event was handled (caller should preventDefault).
   */
  function handlePopupKeydown(
    event: KeyboardEvent,
    filteredCount: number,
  ): { handled: boolean; action?: "select" | "close" } {
    if (!isPopupOpen.value) return { handled: false }

    switch (event.key) {
      case "ArrowDown":
        selectedIndex.value = (selectedIndex.value + 1) % filteredCount
        return { handled: true }
      case "ArrowUp":
        selectedIndex.value = (selectedIndex.value - 1 + filteredCount) % filteredCount
        return { handled: true }
      case "Enter":
        return { handled: true, action: "select" }
      case "Escape":
        closePopup()
        return { handled: true, action: "close" }
      default:
        return { handled: false }
    }
  }

  function closePopup() {
    isPopupOpen.value = false
    query.value = ""
    mentionStartPos.value = -1
    selectedIndex.value = 0
  }

  return {
    isPopupOpen,
    query,
    mentionStartPos,
    selectedIndex,
    detectMention,
    insertMention,
    insertAllMention,
    reconstructMentions,
    clearMentions,
    parseMentions,
    getMentionSegments,
    handlePopupKeydown,
    closePopup,
  }
}
