# discord-agent-bootstrap

A Claude Code plugin that lets **the agent build your Discord bot for you**.

You do exactly one thing by hand: **log into the Discord Developer Portal** in a
browser window the agent opens for you. From there the agent takes over — it creates
the application, creates the bot, flips on all three privileged intents, copies the
token into a local `.env`, gives the bot a randomized cute anime-girl avatar and name,
and hands you an invite link. Click it, and you can DM your new agent right away.

No Discord API key, no manual clicking through settings, no copy-pasting tokens.

---

## Who this is for

Someone whose only tool is **Claude Code on their own computer**. You do not need a
server, a Discord developer account set up in advance, or any prior bot experience.
You need a Discord account you can log into, and that's it.

---

## One-time setup

```bash
# 1. clone wherever you keep projects
git clone <this-repo> discord-agent-bootstrap
cd discord-agent-bootstrap

# 2. install the bootstrap toolchain
pip install -r requirements.txt
python -m playwright install chromium
```

Then install the plugin into Claude Code (so the `/bootstrap-discord-agent` command and
the bootstrap skill are available). Point Claude Code's plugin loader at this folder, or
copy it into your Claude Code plugins directory.

## Bootstrap a bot

In Claude Code, run:

```
/bootstrap-discord-agent
```

or just ask in plain language: *"bootstrap me a Discord agent named Mira"* (drop the
name to get a randomized one).

What happens next:

1. **A Chrome window opens** on the Discord Developer Portal. Log in (and finish any
   2FA). That's your only manual step. The agent **waits/polls** until it sees you're
   logged in.
2. The agent **creates the application + bot**, enables **Presence**, **Server Members**,
   and **Message Content** intents, and **resets + copies the token into `.env`**
   (gitignored — never committed).
3. The agent **generates a cute anime-girl avatar** (SVG, rasterized to PNG because
   Discord rejects SVG) and a **randomized name** (unless you gave one), and applies both.
4. The agent prints an **invite link**. Open it, pick your server (you need *Manage
   Server* on it), and authorize.
5. The agent **starts a minimal "hello" bot** and **polls until it's online**, then tells
   you to DM it. Say hi — it replies.

After that, `run_agent.py` is yours to extend into a real agent (there's a marked
extension point where you plug in an LLM).

---

## What's in here

| Path | Purpose |
|---|---|
| `.claude-plugin/plugin.json` | Plugin manifest (name, version, command + skill discovery). |
| `commands/bootstrap-discord-agent.md` | The `/bootstrap-discord-agent` slash command. |
| `skills/discord-agent-bootstrap/SKILL.md` | **The instruction file the agent follows** to do the whole bootstrap itself. |
| `scripts/portal_automation.py` | Non-headless Playwright drive of the Developer Portal (login poll → app → bot → intents → token). |
| `scripts/generate_avatar.py` | Procedurally generates an anime-girl SVG and rasterizes it to PNG. |
| `scripts/set_identity.py` | `PATCH /users/@me` — sets the bot's username + avatar. |
| `scripts/make_invite.py` | Builds the OAuth2 invite URL. |
| `scripts/run_agent.py` | Minimal hello bot that replies to DMs; prints `AGENT_ONLINE` once connected (your extension point). |

---

## Notes, limits, honesty

- **The Developer Portal has no public "create application" API.** This plugin drives the
  portal's web UI with a real browser instead. That UI changes over time, so the
  automation is written defensively (multiple selector strategies, and it **pauses for you
  to help** if it gets stuck on a CAPTCHA / 2FA / an unexpected screen). Because the
  browser is **visible (non-headless)**, you can always take over a step by hand and the
  script will pick up after it.
- **Your token is a secret.** It is written only to `.env`, which is gitignored. Don't
  paste it anywhere. If it leaks, reset it from the portal's Bot tab.
- **Privileged intents:** toggling all three in the portal is enough while the bot is in
  fewer than 100 servers. Beyond that Discord requires verification — out of scope here.
- A freshly created bot can only DM you once it **shares a server with you**, which is why
  step 4 (the invite) exists.

## License

MIT — see `LICENSE`.
