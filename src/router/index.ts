import { createRouter, createWebHashHistory } from "vue-router"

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
// The actual first-launch detection is handled by the useFirstLaunch composable
// and will be fully wired in Plan 03 when API key management is implemented.
router.beforeEach((to, _from, next) => {
  // Placeholder: first launch redirect will be implemented in Plan 03
  next()
})

export default router
