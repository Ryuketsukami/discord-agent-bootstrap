#!/usr/bin/env python3
"""Drive the Discord Developer Portal in a VISIBLE browser to create a bot.

No Discord API exists for creating an application, so we automate the portal's web UI.
The browser is intentionally non-headless: the only manual step is the user logging in,
and if a selector misses or a CAPTCHA/2FA appears, the user finishes that one step by
hand and this script resumes from page state.

Flags:
  --name NAME       Desired bot/application name. If omitted, a random one is generated.
  --intents-only    Skip creation; just (re)enable the three privileged intents on the
                    app whose id is in .env (DISCORD_APPLICATION_ID).
  --token-only      Skip creation; just reset + recapture the token for the .env app id.

Output contract (stdout):
  NEEDS_HUMAN: <msg>          -> tell the user to do <msg> in the visible browser; we wait.
  BOOTSTRAP_RESULT={json}     -> final status (NEVER contains the token).
The token is written only to .env (DISCORD_BOT_TOKEN).
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
import time
from pathlib import Path

from playwright.sync_api import TimeoutError as PWTimeout
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = ROOT / ".env"
PROFILE_DIR = ROOT / ".browser-profile"
SHOT_DIR = ROOT / ".bootstrap"
PORTAL = "https://discord.com/developers/applications"

ADJ = ["sora", "yume", "hoshi", "tsuki", "aoi", "kira", "miko", "rin", "yuki", "nami",
       "haru", "sumi", "kaze", "rei", "akari", "mina", "nori", "saki", "emi", "lumi"]
NOUN = ["chan", "bell", "petal", "star", "mochi", "cloud", "berry", "lily", "puff",
        "wisp", "dawn", "bloom", "echo", "muse", "nova", "pixie", "sprite", "vail"]


def log(msg: str) -> None:
    print(msg, flush=True)


def needs_human(msg: str) -> None:
    print(f"NEEDS_HUMAN: {msg}", flush=True)


def random_name() -> str:
    return f"{random.choice(ADJ)}{random.choice(NOUN)}{random.randint(0, 99)}"


def set_env_key(key: str, value: str) -> None:
    """Insert or replace KEY=value in .env, preserving other lines and never logging value."""
    if not ENV_PATH.exists():
        ENV_PATH.write_text("", encoding="utf-8")
    lines = ENV_PATH.read_text(encoding="utf-8").splitlines()
    out, found = [], False
    for line in lines:
        if re.match(rf"\s*{re.escape(key)}\s*=", line):
            out.append(f"{key}={value}")
            found = True
        else:
            out.append(line)
    if not found:
        out.append(f"{key}={value}")
    ENV_PATH.write_text("\n".join(out) + "\n", encoding="utf-8")


def get_env_key(key: str) -> str:
    if not ENV_PATH.exists():
        return ""
    for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
        m = re.match(rf"\s*{re.escape(key)}\s*=\s*(.*)", line)
        if m:
            return m.group(1).strip()
    return ""


def screenshot(page, tag: str) -> str:
    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    path = SHOT_DIR / f"portal_{tag}.png"
    try:
        page.screenshot(path=str(path))
    except Exception:
        return ""
    return str(path)


def wait_logged_in(page, timeout_s: int = 1800) -> None:
    """Poll until the user is logged in and the applications page is usable."""
    log("Opening the Developer Portal. Log in in the browser window (finish 2FA if asked).")
    needs_human("Log into the Discord Developer Portal in the open browser window. "
                "I'm waiting and will continue automatically once you're in.")
    page.goto(PORTAL, wait_until="domcontentloaded")
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        url = page.url
        on_login = "/login" in url or "/register" in url
        if not on_login and "/developers/applications" in url:
            # Confirm the app list / New Application affordance is present.
            try:
                if (page.get_by_role("button", name=re.compile("New Application", re.I)).count()
                        or page.get_by_text(re.compile("New Application", re.I)).count()
                        or page.get_by_text(re.compile("Applications", re.I)).count()):
                    log("Detected an authenticated portal session.")
                    return
            except Exception:
                pass
        if on_login:
            # Make sure we end up back at the portal after login.
            pass
        time.sleep(2)
    raise TimeoutError("Timed out waiting for login. Re-run after logging in.")


def click_any(page, *, role=None, names=(), texts=(), timeout=8000) -> bool:
    """Try several strategies to click a control; return True on success."""
    for name in names:
        try:
            loc = page.get_by_role(role or "button", name=re.compile(name, re.I))
            if loc.count():
                loc.first.click(timeout=timeout)
                return True
        except Exception:
            pass
    for text in texts:
        try:
            loc = page.get_by_text(re.compile(text, re.I))
            if loc.count():
                loc.first.click(timeout=timeout)
                return True
        except Exception:
            pass
    return False


def create_application(page, name: str) -> str:
    log(f"Creating application '{name}'.")
    page.goto(PORTAL, wait_until="domcontentloaded")
    page.wait_for_timeout(1500)
    if not click_any(page, names=["New Application"], texts=["New Application"]):
        needs_human("Click the 'New Application' button in the portal.")
        page.wait_for_timeout(6000)
    # Modal: name field + ToS checkbox + Create.
    try:
        field = page.get_by_role("textbox").first
        field.fill(name, timeout=8000)
    except Exception:
        needs_human(f"Type the application name '{name}' into the name field, "
                    "tick the Terms checkbox, then click Create.")
        page.wait_for_timeout(8000)
    # Agree to ToS checkbox if present.
    try:
        cb = page.get_by_role("checkbox")
        if cb.count():
            cb.first.check(timeout=3000)
    except Exception:
        pass
    if not click_any(page, names=["^Create$", "Create"], texts=["^Create$"]):
        needs_human("Click 'Create' to finish creating the application.")
    # Wait until we land on an application page and read its id from the URL.
    deadline = time.time() + 60
    while time.time() < deadline:
        m = re.search(r"/applications/(\d+)", page.url)
        if m:
            app_id = m.group(1)
            log(f"Application created (id={app_id}).")
            return app_id
        page.wait_for_timeout(1000)
    shot = screenshot(page, "create_failed")
    raise RuntimeError(f"Could not confirm application creation. Screenshot: {shot}")


def goto_bot_page(page, app_id: str) -> None:
    page.goto(f"{PORTAL}/{app_id}/bot", wait_until="domcontentloaded")
    page.wait_for_timeout(2000)


def _intent_switch(page, label: str):
    """Locate the toggle switch in the same settings row as the given intent label.

    Anchors on the label text, walks up to the nearest ancestor that actually contains a
    switch, then takes that switch — so each label resolves to its own toggle rather than
    re-reading the first switch on the page.
    """
    lab = page.get_by_text(re.compile(label, re.I)).first
    lab.scroll_into_view_if_needed(timeout=4000)
    return lab.locator("xpath=ancestor::*[.//*[@role='switch']][1]//*[@role='switch']").first


def enable_intents(page, app_id: str) -> None:
    log("Enabling privileged intents: Presence, Server Members, Message Content.")
    goto_bot_page(page, app_id)
    wanted = ["Presence Intent", "Server Members Intent", "Message Content Intent"]
    changed = False
    for label in wanted:
        try:
            sw = _intent_switch(page, label)
            if sw.count() == 0:
                needs_human(f"Turn ON the '{label}' toggle on the Bot page.")
                continue
            if (sw.get_attribute("aria-checked") or "false") != "true":
                sw.click(timeout=4000)
                changed = True
        except Exception:
            needs_human(f"Turn ON the '{label}' toggle on the Bot page.")
    if changed:
        if not click_any(page, names=["Save Changes", "Save"], texts=["Save Changes"]):
            needs_human("Click 'Save Changes' to persist the intents.")
        page.wait_for_timeout(2500)
    # Verify each toggle actually ended up ON; ask for help on any that didn't.
    for label in wanted:
        try:
            sw = _intent_switch(page, label)
            if sw.count() and (sw.get_attribute("aria-checked") or "false") != "true":
                needs_human(f"The '{label}' toggle still looks OFF — turn it ON and click Save.")
        except Exception:
            pass
    log("Intents step done.")


def reset_and_capture_token(page, app_id: str) -> str:
    log("Resetting the bot token and capturing it.")
    goto_bot_page(page, app_id)
    if not click_any(page, names=["Reset Token"], texts=["Reset Token"]):
        needs_human("Click 'Reset Token' on the Bot page.")
        page.wait_for_timeout(5000)
    # Confirmation dialog (and possible 2FA prompt).
    page.wait_for_timeout(1200)
    click_any(page, names=["^Yes, do it!$", "Yes, do it", "^Reset$"], texts=["Yes, do it"])
    # If 2FA is required, the user must enter it in the visible window.
    page.wait_for_timeout(1500)
    if page.get_by_text(re.compile("two-factor|authenticator|2fa|enter.*code", re.I)).count():
        needs_human("Enter your 2FA / authenticator code in the browser to confirm the "
                    "token reset, then wait.")
        # Wait for the code prompt to clear.
        for _ in range(60):
            if not page.get_by_text(re.compile("authenticator|enter.*code", re.I)).count():
                break
            page.wait_for_timeout(2000)
    # Click the Copy button next to the freshly revealed token, then read the clipboard.
    page.wait_for_timeout(1200)
    token = ""
    if click_any(page, names=["^Copy$", "Copy"], texts=["^Copy$"]):
        page.wait_for_timeout(600)
        try:
            token = page.evaluate("() => navigator.clipboard.readText()")
        except Exception:
            token = ""
    if not _looks_like_token(token):
        # Fallback: scrape a token-shaped string from visible text.
        try:
            body = page.inner_text("body")
            for cand in re.findall(r"[A-Za-z0-9_\-]{20,}\.[A-Za-z0-9_\-]{4,}\.[A-Za-z0-9_\-]{20,}", body):
                if _looks_like_token(cand):
                    token = cand
                    break
        except Exception:
            pass
    if not _looks_like_token(token):
        shot = screenshot(page, "token_failed")
        needs_human("Copy the freshly shown bot token manually and paste it into .env as "
                    f"DISCORD_BOT_TOKEN=... (Screenshot: {shot})")
        raise RuntimeError("Could not auto-capture the token.")
    set_env_key("DISCORD_BOT_TOKEN", token)
    log("Token captured and written to .env (not displayed).")
    return token


def _looks_like_token(tok: str) -> bool:
    return bool(tok) and bool(re.match(r"^[A-Za-z0-9_\-]{20,}\.[A-Za-z0-9_\-]{4,}\.[A-Za-z0-9_\-]{20,}$", tok.strip()))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="")
    ap.add_argument("--intents-only", action="store_true")
    ap.add_argument("--token-only", action="store_true")
    args = ap.parse_args()

    name = args.name.strip() or random_name()
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    SHOT_DIR.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as pw:
        ctx = pw.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE_DIR),
            headless=False,
            viewport={"width": 1280, "height": 900},
            args=["--no-first-run", "--no-default-browser-check"],
        )
        try:
            ctx.grant_permissions(["clipboard-read", "clipboard-write"],
                                  origin="https://discord.com")
        except Exception:
            pass
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        try:
            wait_logged_in(page)

            if args.intents_only or args.token_only:
                app_id = get_env_key("DISCORD_APPLICATION_ID")
                if not app_id:
                    raise RuntimeError("DISCORD_APPLICATION_ID missing from .env; "
                                       "run a full bootstrap first.")
                if args.intents_only:
                    enable_intents(page, app_id)
                if args.token_only:
                    reset_and_capture_token(page, app_id)
                result = {"app_id": app_id, "name": get_env_key("DISCORD_BOT_NAME") or name,
                          "mode": "intents-only" if args.intents_only else "token-only"}
            else:
                app_id = create_application(page, name)
                set_env_key("DISCORD_APPLICATION_ID", app_id)
                set_env_key("DISCORD_BOT_NAME", name)
                enable_intents(page, app_id)
                reset_and_capture_token(page, app_id)
                result = {"app_id": app_id, "name": name, "mode": "full",
                          "intents": ["presence", "members", "message_content"]}

            print("BOOTSTRAP_RESULT=" + json.dumps(result), flush=True)
            return 0
        except (PWTimeout, TimeoutError, RuntimeError) as e:
            shot = screenshot(page, "error")
            print("BOOTSTRAP_RESULT=" + json.dumps({"error": str(e), "screenshot": shot}),
                  flush=True)
            return 1
        finally:
            # Keep the window briefly so the user can see the end state, then close.
            try:
                page.wait_for_timeout(1500)
            except Exception:
                pass
            ctx.close()


if __name__ == "__main__":
    sys.exit(main())
