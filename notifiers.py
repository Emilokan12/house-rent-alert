import os
import time
import requests
from dotenv import load_dotenv
from model import (Property, get_unnotified_for, mark_notified,
                   get_linked_users, get_criteria, link_telegram)
from filters import filter_properties

load_dotenv()
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
API = f"https://api.telegram.org/bot{TOKEN}"
_last_update_id = 0


def format_message(prop: Property) -> str:
    price = f"₦{prop.price:,.0f}" if prop.price else "Price not listed"
    return (
        f"🏠 {prop.title or 'New listing'}\n"
        f"💰 {price}\n"
        f"📍 {prop.location or 'Location not listed'}\n"
        f"🛏 {prop.bedrooms if prop.bedrooms is not None else '?'} bed(s)\n"
        f"🔗 {prop.url}"
    )


def send_message(chat_id, text: str) -> bool:
    try:
        r = requests.post(f"{API}/sendMessage", data={"chat_id": chat_id, "text": text}, timeout=15)
        r.raise_for_status()
        return True
    except requests.RequestException as e:
        print("Telegram send failed:", e)
        return False


def process_updates() -> int:
    """Read new messages sent to the bot and link chats for '/start CODE'."""
    global _last_update_id
    try:
        r = requests.get(f"{API}/getUpdates",
                         params={"offset": _last_update_id + 1, "timeout": 0}, timeout=15)
        r.raise_for_status()
        updates = r.json().get("result", [])
    except requests.RequestException as e:
        print("getUpdates failed:", e)
        return 0

    linked = 0
    for u in updates:
        _last_update_id = max(_last_update_id, u["update_id"])
        msg = u.get("message") or {}
        text = (msg.get("text") or "").strip()
        chat_id = (msg.get("chat") or {}).get("id")
        if chat_id and text.startswith("/start "):
            code = text.split(maxsplit=1)[1]
            if link_telegram(code, chat_id):
                send_message(chat_id, "✅ Connected! You'll get rental alerts here.")
                linked += 1
            else:
                send_message(chat_id, "That link is invalid or already used. Create a new one on the website.")
    return linked


def notify_all() -> int:
    """For every linked user, send the new listings that match their own criteria."""
    sent = 0
    for user in get_linked_users():
        criteria = get_criteria(user.id)
        for prop in filter_properties(get_unnotified_for(user.id), criteria):
            if send_message(user.telegram_chat_id, format_message(prop)):
                mark_notified(user.id, prop.id)
                sent += 1
                time.sleep(1)
    return sent


if __name__ == "__main__":
    print("Linked:", process_updates())
    print("Alerts sent:", notify_all())