---
phase: 01-foundation-and-infrastructure
plan: 03
subsystem: ui, settings, auth
tags: [vue3, shadcn-vue, tauri-plugin-keyring, sonner, tabs, dark-mode, api-key-validation, first-launch]

# Dependency graph
requires:
  - phase: 01-01
    provides: "Tauri 2 desktop shell with Vue 3, router, settings store, theme composable"
  - phase: 01-02
    provides: "Python FastAPI backend with proxy_request, /api/keys/validate endpoint"
provides:
  - "Settings page with tabbed layout (API Keys, General, About)"
  - "API key management: validate via backend, store in OS keychain, display masked"
  - "First-launch flow gating navigation behind valid API key"
  - "Dark mode three-way toggle (System/Dark/Light) defaulting to Dark"
  - "Dev sidecar shim and placeholder app icons"
affects: [02-01, 02-02, 03-01]

# Tech tracking
tech-stack:
  added: [tauri-plugin-keyring, shadcn-vue-tabs, shadcn-vue-input, shadcn-vue-label, shadcn-vue-sonner, shadcn-vue-toggle-group, shadcn-vue-switch]
  patterns: [composable-keyring-ops, first-launch-navigation-guard, proxy-request-key-validation, masked-key-display]

key-files:
  created:
    - src/views/SettingsView.vue
    - src/components/settings/ApiKeysTab.vue
    - src/components/settings/GeneralTab.vue
    - src/components/settings/AboutTab.vue
    - src/composables/useApiKeys.ts
    - src/__tests__/keyring.test.ts
    - backend/tests/test_keys.py
    - src-tauri/binaries/backend-aarch64-apple-darwin
    - src-tauri/icons/
  modified:
    - src/composables/useFirstLaunch.ts
    - src/router/index.ts
    - src/App.vue
    - src/assets/index.css
    - vite.config.ts

key-decisions:
  - "API keys stored exclusively in OS keychain via tauri-plugin-keyring, never in files or SQLite"
  - "Key validation routes through Python backend to avoid CORS with provider APIs"
  - "First valid key during first-launch auto-navigates to main view"
  - "Dark theme uses neutral grays instead of bluish tones (user preference)"
  - "Vite dev server port set to 1420 to match Tauri devUrl configuration"

patterns-established:
  - "useApiKeys composable: saveKey/getKey/deleteKey/validateKey/hasAnyKey/maskKey via keyring"
  - "First-launch guard: beforeEach checks isFirstLaunch, redirects to /settings"
  - "Sonner toast notifications for success/error feedback on key validation"
  - "Tabbed settings page with component-per-tab pattern"

requirements-completed: [SETT-01, SETT-02, SETT-03, UIUX-03]

# Metrics
duration: 25min
completed: 2026-03-12
---

# Phase 1 Plan 03: Settings + API Keys Summary

**Tabbed settings page with API key validation via backend, OS keychain storage via tauri-plugin-keyring, dark mode toggle, and first-launch gating flow**

## Performance

- **Duration:** 25 min
- **Started:** 2026-03-12T04:00:00Z
- **Completed:** 2026-03-12T04:25:00Z
- **Tasks:** 2
- **Files modified:** 34

## Accomplishments
- Settings page with three tabs (API Keys, General, About) using shadcn-vue Tabs
- API key management for OpenAI and Anthropic: validate through backend, store in OS keychain, display masked
- First-launch flow that redirects to settings and requires at least one valid key before allowing navigation
- Dark mode three-way toggle (System/Dark/Light) wired to theme composable, defaulting to Dark
- Backend and frontend test suites for key validation and keyring operations
- Dev sidecar shim script and placeholder app icons for Tauri builds

## Task Commits

Each task was committed atomically:

1. **Task 1: Build Settings page with API key management, dark mode toggle, and first-launch flow** - `90b5bf0` (feat)
2. **Task 2: Verify complete Phase 1 experience** - `c492848` (fix - verification fixes applied during human verification)

## Files Created/Modified
- `src/views/SettingsView.vue` - Tabbed settings page with welcome banner for first launch
- `src/components/settings/ApiKeysTab.vue` - API key forms for OpenAI and Anthropic with validate/save/delete
- `src/components/settings/GeneralTab.vue` - Three-way theme toggle (System/Dark/Light)
- `src/components/settings/AboutTab.vue` - App name, version, description
- `src/composables/useApiKeys.ts` - Key CRUD via keyring, validation via backend proxy
- `src/composables/useFirstLaunch.ts` - Checks if any API key exists, exposes isFirstLaunch
- `src/router/index.ts` - Navigation guard redirecting to settings on first launch
- `src/__tests__/keyring.test.ts` - Tests for maskKey and keyring operation contracts
- `backend/tests/test_keys.py` - Tests for API key validation endpoints with mocked HTTP
- `src-tauri/binaries/backend-aarch64-apple-darwin` - Dev sidecar shim script
- `src-tauri/icons/` - Placeholder app icons (32x32, 128x128, icns, ico)
- `vite.config.ts` - Added port 1420 to match Tauri devUrl
- `src/App.vue` - Moved Toaster outside conditional rendering chain
- `src/assets/index.css` - Neutral gray dark theme colors

## Decisions Made
- API keys stored exclusively in OS keychain via tauri-plugin-keyring -- never in localStorage, SQLite, or files
- Key validation routed through Python backend to avoid CORS issues with provider APIs
- First valid key during first-launch auto-navigates to main view (no manual "Continue" button)
- Dark theme uses neutral grays instead of bluish tones per user feedback during verification
- Vite dev server port pinned to 1420 to match Tauri devUrl configuration

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Vite port mismatch with Tauri devUrl**
- **Found during:** Task 2 (verification)
- **Issue:** Vite dev server started on random port, but Tauri devUrl expects port 1420
- **Fix:** Added `server: { port: 1420 }` to vite.config.ts
- **Files modified:** vite.config.ts
- **Verification:** App loads correctly in Tauri dev mode
- **Committed in:** c492848

**2. [Rule 1 - Bug] Vue template error with Toaster placement**
- **Found during:** Task 2 (verification)
- **Issue:** Sonner Toaster component placed inside v-if/v-else chain caused Vue render error
- **Fix:** Moved Toaster outside the conditional rendering block in App.vue
- **Files modified:** src/App.vue
- **Verification:** App renders without errors, toasts display correctly
- **Committed in:** c492848

**3. [Rule 1 - Bug] Dark theme bluish tones**
- **Found during:** Task 2 (verification, user feedback)
- **Issue:** Dark theme used bluish-tinted grays that didn't match desired aesthetic
- **Fix:** Changed CSS custom properties to neutral gray values
- **Files modified:** src/assets/index.css
- **Verification:** User approved neutral gray appearance
- **Committed in:** c492848

---

**Total deviations:** 3 auto-fixed (2 bugs, 1 blocking)
**Impact on plan:** All fixes necessary for correct app operation. No scope creep.

## Issues Encountered
- Dev sidecar shim script needed for `npx tauri dev` to find the backend binary -- created a shell script that forwards to Python
- Placeholder icons required for Tauri build to succeed without errors

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Complete Phase 1 foundation is operational: Tauri shell, Vue frontend, Python backend, settings, API keys, dark mode
- Ready for Phase 2: Personality management (CRUD for AI personalities stored in SQLite)
- proxy_request pattern established for all future backend communication
- Keyring pattern established for secure credential storage

## Self-Check: PASSED

All 9 key files verified present on disk. Both commits (90b5bf0, c492848) verified in git log.

---
*Phase: 01-foundation-and-infrastructure*
*Completed: 2026-03-12*
