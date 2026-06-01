#!/usr/bin/env python3
"""Minimal "hello" Discord bot — proves the bootstrap pipeline and is your extension point.

It logs in with DISCORD_BOT_TOKEN from .env, prints `AGENT_ONLINE name=... id=...` once the
gateway accepts the connection (that line is the signal the bootstrap polls for), and replies
to direct messages. Swap the body of `generate_reply` for a real LLM call to make it an agent.

Usage:
  python run_agent.py
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import discord
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

TOKEN = os.environ.get("DISCORD_BOT_TOKEN", "").strip()
NAME = os.environ.get("DISCORD_BOT_NAME", "agent").strip()


def generate_reply(user_text: str) -> str:
    """<<< EXTENSION POINT >>>
    Replace this with a call to your LLM (e.g. the Anthropic API) to turn this hello bot
    into a real agent. For now it just greets and echoes so you can verify DMs work.
    """
    return f"Hi! I'm {NAME}, freshly bootstrapped and online. You said: {user_text!r}"


def main() -> int:
    if not TOKEN:
        print("ERROR: DISCORD_BOT_TOKEN missing from .env. Run the bootstrap first.", flush=True)
        return 2

    intents = discord.Intents.default()
    intents.message_content = True
    client = discord.Client(intents=intents)

    @client.event
    async def on_ready():
        print(f"AGENT_ONLINE name={client.user} id={client.user.id}", flush=True)
        print("DM the bot on Discord to test it. Ctrl-C here to stop.", flush=True)

    @client.event
    async def on_message(message: discord.Message):
        if message.author == client.user:
            return
        is_dm = isinstance(message.channel, discord.DMChannel)
        mentioned = client.user in getattr(message, "mentions", [])
        if is_dm or mentioned:
            await message.channel.send(generate_reply(message.content))

    try:
        client.run(TOKEN)
    except discord.PrivilegedIntentsRequired:
        print("PRIVILEGED_INTENTS_REQUIRED: the privileged intents are not enabled on this "
              "bot. Re-run: python scripts/portal_automation.py --intents-only", flush=True)
        return 3
    except discord.LoginFailure:
        print("LOGIN_FAILED: the token in .env is invalid. Re-run: "
              "python scripts/portal_automation.py --token-only", flush=True)
        return 4
    return 0


if __name__ == "__main__":
    sys.exit(main())
