
import os
import json
import re
import requests
from bs4 import BeautifulSoup

CHANNELS = {
    "نقدی (پله)": "NaghdPele",
    "طوفان هریرود": "ToofanHarirodOfficial",
}

BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")
STATE_FILE = "state.json"

def load_state():
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}

def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)

def get_messages(channel):
    url = f"https://t.me/s/{channel}"
    response = requests.get(
        url,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    messages = []

    for item in soup.select(".tgme_widget_message_wrap"):
        post = item.select_one(".tgme_widget_message")
        text = item.select_one(".tgme_widget_message_text")

        if not post or not text:
            continue

        post_id = post.get("data-post", "")
        message_text = text.get_text(" ", strip=True)

        if post_id and message_text:
            messages.append((post_id, message_text))

    return messages

def send_alert(channel_name, message):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    response = requests.post(
        url,
        data={
            "chat_id": CHAT_ID,
            "text": f"🔔 پیام جدید از {channel_name}\n\n{message[:3500]}"
        },
        timeout=30
    )
    response.raise_for_status()

def main():
    if not BOT_TOKEN or not CHAT_ID:
        raise RuntimeError("BOT_TOKEN یا CHAT_ID تنظیم نشده است.")

    state = load_state()

    for channel_name, username in CHANNELS.items():
        try:
            messages = get_messages(username)

            if not messages:
                print(f"No messages found: {username}")
                continue

            previous = state.get(username)

            if previous is None:
                state[username] = messages[-1][0]
                print(f"Initial setup: {username}")
                continue

            new_messages = []
            for post_id, message_text in messages:
                if post_id == previous:
                    new_messages = []
                    continue
                new_messages.append((post_id, message_text))

            for post_id, message_text in new_messages:
                if re.search(r"\d|[۰-۹]|[٠-٩]", message_text):
                    send_alert(channel_name, message_text)
                    print(f"Alert sent: {username} / {post_id}")

            state[username] = messages[-1][0]

        except Exception as error:
            print(f"Error in {username}: {error}")

    save_state(state)

if __name__ == "__main__":
    main()
