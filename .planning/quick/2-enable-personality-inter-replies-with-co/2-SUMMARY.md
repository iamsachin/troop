---
phase: quick-2
plan: 01
one_liner: "Inter-reply system enabling personalities to respond to each other with strict relevance gating and configurable max rounds"
completed: "2026-03-14T11:35:32Z"
duration: "3m"
tasks_completed: 2
tasks_total: 2
key_files:
  created: []
  modified:
    - backend/services/relevance.py
    - backend/api/orchestrate.py
    - src/types/models.ts
    - src/composables/useStreaming.ts
    - src/composables/useOrchestration.ts
    - src/components/settings/GeneralTab.vue
decisions:
  - "Inter-reply relevance uses fixed 0.8 confidence threshold (fail-closed) vs regular relevance which is configurable (fail-open)"
  - "Inter-replies do not use MCP tools to keep complexity low and responses fast"
  - "Inter-reply history includes trigger message prefixed with personality name for context"
---

# Quick Task 2: Enable Personality Inter-Replies Summary

Inter-reply system enabling personalities to respond to each other with strict relevance gating and configurable max rounds (0-3).

## Commits

| Task | Name | Commit | Key Files |
|------|------|--------|-----------|
| 1 | Backend inter-reply orchestration and relevance | 9c1fc37 | backend/services/relevance.py, backend/api/orchestrate.py |
| 2 | Frontend settings UI and orchestration payload | 800a1f2 | src/types/models.ts, src/composables/useStreaming.ts, src/composables/useOrchestration.ts, src/components/settings/GeneralTab.vue |

## What Was Built

### Backend (Task 1)

**relevance.py** - Added `check_inter_reply_relevance()` function with:
- Strict system prompt that only triggers replies for genuine expertise, substantive disagreements, or direct references
- Fixed 0.8 confidence threshold (inter-replies should be rare and meaningful)
- Fail-closed behavior (returns False on error, opposite of regular relevance which fails open)
- Same provider dispatch pattern as `check_relevance` (OpenAI/Anthropic)

**orchestrate.py** - Added Phase 3.5 inter-reply loop:
- `max_inter_replies` field on `OrchestrateRequest` (default: 1)
- Collects personality responses during Phase 3 streaming via `personality_responses` dict
- After Phase 3, iterates up to `max_inter_replies` rounds
- For each response, checks if any OTHER personality should reply (skips self-replies)
- Emits `inter_reply_start` SSE event with `personality_id` and `replying_to_personality_id`
- Streams inter-reply using same queue pattern, without MCP tools
- Breaks early if no replies triggered in a round
- Tracks usage and activity logs for inter-replies

### Frontend (Task 2)

**models.ts** - Added `"inter_reply_start"` to `OrchestrateEvent.type` union and `replying_to_personality_id` optional field.

**useStreaming.ts** - Added `max_inter_replies` to `OrchestratePayload` interface.

**useOrchestration.ts** - Loads `max_inter_replies` from settings API and passes in payload. Handles `inter_reply_start` event by setting personality status to "streaming".

**GeneralTab.vue** - Added "Personality Inter-Replies" select dropdown with options: Disabled (0), 1 round (default), 2 rounds, 3 rounds. Loads/saves via settings API with toast feedback.

## Deviations from Plan

None - plan executed exactly as written.

## Verification

- Python syntax validates for both modified files
- OrchestrateRequest model accepts max_inter_replies field with default of 1
- check_inter_reply_relevance imports correctly
- TypeScript compiles with zero errors (vue-tsc --noEmit clean)
