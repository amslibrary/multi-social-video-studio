---
name: batch-scheduler
description: >-
  Manage approval-gated multi-platform schedules in SQLite, normalize local timestamps to UTC ISO-8601, prevent duplicate publishes via SHA-256 content fingerprints, and trigger automated queue sweeps.
---

# Batch Scheduler & Approval Gate

Coordinates multi-platform dates/times cleanly while guaranteeing nothing publishes publicly by accident.

## Safety Controls
1. **Approval Required**: Every job defaults to `draft` -> user/agent explicitly toggles `approved=true` before dispatch.
2. **UTC Normalization**: Stores user's chosen local/target timezone string alongside strict UTC `YYYY-MM-DDTHH:MM:SSZ` for Postiz and social APIs.
3. **Idempotent Deduplication**: Computes SHA-256 of the exported file + platform + scheduled timestamp so retries never double-post the same video.
4. **Queue Polling**: Supports one-shot immediate execution, scheduled future timestamps (`POSTIZ` native queue), or recurring `/schedule` Antigravity triggers.
