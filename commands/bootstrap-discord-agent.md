---
description: Bootstrap a brand-new Discord bot end-to-end — the agent drives the Developer Portal, enables all privileged intents, writes the token to .env, sets a cute avatar + name, and hands you an invite link.
argument-hint: "[bot name (optional)]"
---

You are bootstrapping a Discord bot for the user, doing nearly all of the work yourself.

The user's requested bot name (may be empty — if empty, you will randomize it):
`$ARGUMENTS`

Follow the bootstrap procedure exactly as written in the skill
`discord-agent-bootstrap` (`skills/discord-agent-bootstrap/SKILL.md`). Load that skill
now and execute it step by step. Do not skip the login-poll step, do not commit the
token, and do not run the browser headless.
