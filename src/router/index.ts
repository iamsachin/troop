import { createRouter, createWebHashHistory } from "vue-router"
import { hasAnyKey } from "@/composables/useApiKeys"

const router = createRouter({
  history: createWebHashHistory(),
  routes: [
    {
      path: "/",
      name: "main",
      component: () => import("@/views/MainView.vue"),
    },
    {
      path: "/settings",
      name: "settings",
      component: () => import("@/views/SettingsView.vue"),
    },
  ],
})

// Navigation guard: redirect to settings on first launch (no valid API key)
let firstLaunchChecked = false
let isFirstLaunch = false

router.beforeEach(async (to) => {
  // Only check once on app startup
  if (!firstLaunchChecked) {
    try {
      const hasKey = await hasAnyKey()
      isFirstLaunch = !hasKey
    } catch {
      isFirstLaunch = true
    }
    firstLaunchChecked = true
  }

  // If first launch and not going to settings, redirect to settings
  if (isFirstLaunch && to.name !== "settings") {
    return { name: "settings" }
  }
})

/**
 * Called after the first valid API key is saved to allow navigation.
 */
export function markFirstLaunchComplete() {
  isFirstLaunch = false
}

export default router
