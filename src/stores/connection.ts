import { defineStore } from "pinia"
import { ref, computed } from "vue"

export const useConnectionStore = defineStore("connection", () => {
  const isConnected = ref(false)
  const isLoading = ref(true)
  const error = ref<string | null>(null)
  const reconnecting = ref(false)

  /** True when backend was connected but connection was lost */
  const isReconnecting = computed(() => reconnecting.value && !isConnected.value)

  function setConnected() {
    isConnected.value = true
    isLoading.value = false
    error.value = null
    reconnecting.value = false
  }

  function setDisconnected() {
    if (isConnected.value) {
      // Was previously connected -- enter reconnecting state
      reconnecting.value = true
    }
    isConnected.value = false
  }

  function setError(message: string) {
    error.value = message
    isLoading.value = false
    isConnected.value = false
  }

  function setLoading() {
    isLoading.value = true
    error.value = null
  }

  function reset() {
    isConnected.value = false
    isLoading.value = true
    error.value = null
    reconnecting.value = false
  }

  return {
    isConnected,
    isLoading,
    error,
    reconnecting,
    isReconnecting,
    setConnected,
    setDisconnected,
    setError,
    setLoading,
    reset,
  }
})
