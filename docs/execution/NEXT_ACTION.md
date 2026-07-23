# Next action

- **Current point:** Timeline export/preflight/status and continuity-report/acknowledgement controls are available through a dedicated Studio frontend module. The Skill Registry now validates the eight domain packages and Director plans persist required Skill/tool/capability metadata.
- **Last command:** Backend targeted Skill/Director tests; backend full test suite and Ruff; migrate a clean SQLite database to `0013_continuity_reports`; regenerate OpenAPI client types; TypeScript typecheck; Vite production build.
- **Result:** targeted Skill/Director verification passed; backend verification passed (85 passed, 2 skipped); Ruff, generated client types, TypeScript, and Vite build passed.
- **Next implementation:** In `backend/app/application/director.py`, add explicit AgentRun state transitions (`planning` through terminal states), cancellation/retry, and a reviewer that records GenerationJob outcomes in the existing AgentStep/ToolCall records. Keep all job creation through `create_job` and the existing confirmation policy.
- **Known risks:** The installed FFmpeg build lacks `libx264`, so exports remain correctly blocked until an approved H.264-capable runtime is configured. ComfyUI loopback output URLs require an explicit trusted-local media policy before local generation output can be persisted; the current safe downloader deliberately rejects loopback URLs.
