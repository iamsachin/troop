import { ref, type Ref } from "vue"

export function useAutoScroll(
  containerRef: Ref<HTMLElement | null>,
  threshold = 100,
) {
  const isNearBottom = ref(true)
  const showJumpButton = ref(false)

  /** Check scroll position -- call from scroll event handler. */
  function onScroll() {
    const el = containerRef.value
    if (!el) return

    const distanceFromBottom = el.scrollHeight - el.scrollTop - el.clientHeight
    isNearBottom.value = distanceFromBottom < threshold
    showJumpButton.value = !isNearBottom.value
  }

  /** Auto-scroll to bottom if user is near bottom (instant, no jank during streaming). */
  function autoScroll() {
    const el = containerRef.value
    if (!el || !isNearBottom.value) return

    el.scrollTo({ top: el.scrollHeight, behavior: "instant" })
  }

  /** Smooth scroll to bottom (user-initiated jump). */
  function scrollToBottom() {
    const el = containerRef.value
    if (!el) return

    el.scrollTo({ top: el.scrollHeight, behavior: "smooth" })
    // Update state after scroll completes
    isNearBottom.value = true
    showJumpButton.value = false
  }

  return { isNearBottom, showJumpButton, scrollToBottom, autoScroll, onScroll }
}
