#!/usr/bin/env python3
"""Set the bot's username and avatar via PATCH /users/@me.

Reads DISCORD_BOT_TOKEN from .env. The avatar must be a raster image (PNG/JPG/GIF) encoded
as a base64 data URI — Discord rejects SVG, which is why generate_avatar.py emits PNG.

Usage:
  python set_identity.py --name "Mira" --avatar .bootstrap/avatar.png
"""
from __future__ import annotations

import argparse
import base64
import re
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = ROOT / ".env"
API = "https://discord.com/api/v10/users/@me"


def get_env_key(key: str) -> str:
    if not ENV_PATH.exists():
        return ""
    for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith(f"{key}="):
            return line.split("=", 1)[1].strip()
    return ""


def sanitize_username(name: str) -> str:
    """Conform to Discord's bot-username rules: 2-32 chars, no '@ # : ```', no 'discord'."""
    name = re.sub(r"discord", "", name, flags=re.I)
    for bad in ("@", "#", ":", "`"):
        name = name.replace(bad, "")
    name = name.strip()
    if len(name) < 2:
        name = "agent"
    return name[:32]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--avatar", required=True)
    args = ap.parse_args()

    token = get_env_key("DISCORD_BOT_TOKEN")
    if not token:
        print("ERROR: DISCORD_BOT_TOKEN missing from .env. Run portal_automation.py first.",
              flush=True)
        return 2

    payload = {"username": sanitize_username(args.name)}
    av = Path(args.avatar)
    if av.exists():
        b64 = base64.b64encode(av.read_bytes()).decode("ascii")
        payload["avatar"] = f"data:image/png;base64,{b64}"
    else:
        print(f"WARNING: avatar not found at {av}; setting name only.", flush=True)

    r = requests.patch(API, headers={"Authorization": f"Bot {token}",
                                     "Content-Type": "application/json"},
                       json=payload, timeout=30)
    if r.status_code == 200:
        data = r.json()
        uname = data.get("username")
        disc = data.get("discriminator", "0")
        tag = uname if disc in ("0", None, "") else f"{uname}#{disc}"
        print(f"IDENTITY_OK name={tag} id={data.get('id')}", flush=True)
        return 0
    if r.status_code == 429:
        retry = r.json().get("retry_after", "?")
        print(f"RATE_LIMITED retry_after={retry}s — bot username changes are limited "
              "(~2/hour). Wait and rerun, or keep the current name.", flush=True)
        return 3
    if r.status_code == 400:
        print(f"REJECTED name='{args.name}': {r.text}. Try a variant "
              f"(e.g. '{args.name}_'), then rerun.", flush=True)
        return 4
    print(f"ERROR status={r.status_code}: {r.text}", flush=True)
    return 5


if __name__ == "__main__":
    sys.exit(main())
