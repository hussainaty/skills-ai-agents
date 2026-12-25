# Source

Copy of https://github.com/maarudth/claude-collab at `cb274a0`, redistributed under its own LICENSE (kept in this folder). Changes, if any, are listed in the repository's VENDOR.md.

Local changes (2026-12-25): dependencies refreshed in `package-lock.json` and `zod` moved to 4.6.7, which clears the critical and high advisories
(12 before, 1 low left, in the build-only `esbuild`). Type check and `test/host-compat.mjs` pass (10 of 10).
`.agents/skills/piv-*` come from https://github.com/coleam00/skills (MIT); its licence is in `.agents/skills/LICENSE-coleam00`.
