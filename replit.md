# Workspace

## Overview

pnpm workspace monorepo using TypeScript. Each package manages its own dependencies.

## Stack

- **Monorepo tool**: pnpm workspaces
- **Node.js version**: 24
- **Package manager**: pnpm
- **TypeScript version**: 5.9
- **API framework**: Express 5
- **Database**: PostgreSQL + Drizzle ORM
- **Validation**: Zod (`zod/v4`), `drizzle-zod`
- **API codegen**: Orval (from OpenAPI spec)
- **Build**: esbuild (CJS bundle)

## Key Commands

- `pnpm run typecheck` — full typecheck across all packages
- `pnpm run build` — typecheck + build all packages
- `pnpm --filter @workspace/api-spec run codegen` — regenerate API hooks and Zod schemas from OpenAPI spec
- `pnpm --filter @workspace/db run push` — push DB schema changes (dev only)
- `pnpm --filter @workspace/api-server run dev` — run API server locally

See the `pnpm-workspace` skill for workspace structure, TypeScript setup, and package details.

## Telegram Bot (`bot/`)

Standalone Python Telegram bot for downloading Instagram content (stories, highlights, posts, reels). Not a workspace package; runs via the `Telegram Bot` workflow.

- **Entry point**: `bot/main.py`
- **Downloader**: `bot/downloader.py` (yt-dlp for posts/reels, instaloader for stories/highlights/profile)
- **UI templates**: `bot/ui.py` (Arabic, inline keyboards, HTML formatted messages)
- **Required secret**: `TELEGRAM_BOT_TOKEN`
- **Optional secrets** (for stories/highlights): `INSTAGRAM_USERNAME`, `INSTAGRAM_PASSWORD`
- **Run**: `cd bot && python main.py`
