# Third-party skills in `vendor/`

Copies of other people's open-source skills under their own licences (each folder keeps its LICENSE). All credit to their authors.

| Folder | Upstream | License | Local changes |
|---|---|---|---|
| `vendor/agent-pods` | [jgharbieh/agent-pods](https://github.com/jgharbieh/agent-pods) | MIT | none. Frozen: upstream is archived |
| `vendor/claude-collab` | [maarudth/claude-collab](https://github.com/maarudth/claude-collab) | Apache-2.0 | 3 lines added to `package.json`; LF line endings; 2026-12-25: lockfile refreshed and `zod` 4.6.7 (security); MIT licence added for the bundled `piv-*` skills |
| `vendor/graphify` | [Graphify-Labs/graphify](https://github.com/Graphify-Labs/graphify) v0.9.133 | Apache-2.0 (NOTICE: earlier parts MIT) | Updated 2026-12-25 from v0.9.34; skill file and references only; LICENSE, NOTICE and LICENSE-MIT from the same release. CLI must be 0.9.115 or later (GHSA-g6c9-j4vm-mwq4) |
| `vendor/error-analysis` | [hamelsmu/evals-skills](https://github.com/hamelsmu/evals-skills) | MIT | skill folder only; LICENSE fetched from upstream. Frozen: upstream is archived, see `error-discovery` |
| `vendor/error-discovery` | [ai-evals-course/evals-skills](https://github.com/ai-evals-course/evals-skills) @ `80d5f7b` | Apache-2.0 | Added 2026-12-25; `skills/error-discovery` without `agents/openai.yaml`; LICENSE from upstream |
