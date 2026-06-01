#!/usr/bin/env python3
"""Build and print the OAuth2 invite URL for the bot.

Reads DISCORD_APPLICATION_ID from .env. The user opens this URL, picks a server they manage
(needs Manage Server), and authorizes — that gives the bot a mutual guild so it can DM them.

Usage:
  python make_invite.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = ROOT / ".env"

# Sensible message-agent permissions, summed from named Discord permission bit flags
# (https://discord.com/developers/docs/topics/permissions). DMs need no guild perms;
# these make the bot useful inside the server the user invites it to.
PERMS = (
    (1 << 10)   # VIEW_CHANNEL
    | (1 << 11)  # SEND_MESSAGES
    | (1 << 14)  # EMBED_LINKS
    | (1 << 15)  # ATTACH_FILES
    | (1 << 16)  # READ_MESSAGE_HISTORY
    | (1 << 6)   # ADD_REACTIONS
    | (1 << 31)  # USE_APPLICATION_COMMANDS
)


def get_env_key(key: str) -> str:
    if not ENV_PATH.exists():
        return ""
    for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith(f"{key}="):
            return line.split("=", 1)[1].strip()
    return ""


def main() -> int:
    app_id = get_env_key("DISCORD_APPLICATION_ID")
    if not app_id:
        print("ERROR: DISCORD_APPLICATION_ID missing from .env. Run portal_automation.py first.",
              flush=True)
        return 2
    url = (f"https://discord.com/oauth2/authorize?client_id={app_id}"
           f"&permissions={PERMS}&scope=bot+applications.commands")
    print(f"INVITE_URL={url}", flush=True)
    print("Open this link, choose a server where you have 'Manage Server', and authorize. "
          "If you have no server, create one in Discord first (+ -> Create My Own).",
          flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
