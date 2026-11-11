import os
import time
import requests
from dotenv import load_dotenv
from model import Property, get_unnotified, mark_notified
from filters import filter_properties

load_dotenv()
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")


def format_message(prop: Property) -> str:
    price = f"₦{prop.price:,.0f}" if prop.price else "Price not listed"
    return (
        f"🏠 {prop.title or 'New listing'}\n"
        f"💰 {price}\n"
        f"📍 {prop.location or 'Location not listed'}\n"
        f"🛏 {prop.bedrooms if prop.bedrooms is not None else '?'} bed(s)\n"
        f"🔗 {prop.url}"
    )


def send_message(text: str) -> bool:
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    try:
        r = requests.post(url, data={"chat_id": CHAT_ID, "text": text}, timeout=15)
        r.raise_for_status()
        return True
    except requests.RequestException as e:
        print("Telegram send failed:", e)
        return False


def notify_new() -> int:
    """Send alerts for unnotified listings that match your filters."""
    sent = 0
    for prop in filter_properties(get_unnotified()):
        if send_message(format_message(prop)):
            mark_notified(prop.id)
            sent += 1
            time.sleep(1)
    return sent


if __name__ == "__main__":
    if not TOKEN or not CHAT_ID:
        print("Missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID in .env")
    else:
        print(f"Sent {notify_new()} alerts")