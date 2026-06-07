import tweepy
import schedule
import time
import requests
import random
from datetime import datetime
import xml.etree.ElementTree as ET

from dotenv import load_dotenv
import os

load_dotenv()

API_KEY       = os.getenv("API_KEY")
API_SECRET    = os.getenv("API_SECRET")
BEARER_TOKEN  = os.getenv("BEARER_TOKEN")
ACCESS_TOKEN  = os.getenv("ACCESS_TOKEN")
ACCESS_SECRET = os.getenv("ACCESS_SECRET")

# ============================================================
# YOUR CREDENTIALS
# ============================================================

# ============================================================
# CRYPTO + DEV NEWS FEEDS
# ============================================================
RSS_FEEDS = {
    "crypto": [
        "https://www.coindesk.com/arc/outboundfeeds/rss/",
        "https://cointelegraph.com/rss",
        "https://decrypt.co/feed",
        "https://thedefiant.io/feed",
    ],
    "dev": [
        "https://github.blog/feed/",
        "https://dev.to/feed",
        "https://hnrss.org/frontpage",
        "https://techcrunch.com/category/artificial-intelligence/feed/",
    ]
}

def fetch_news():
    headlines = {"crypto": [], "dev": []}
    for category, feeds in RSS_FEEDS.items():
        for url in feeds:
            try:
                resp = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
                root = ET.fromstring(resp.content)
                for item in root.findall(".//item")[:3]:
                    title = item.find("title")
                    if title is not None and title.text:
                        headlines[category].append(title.text.strip())
            except Exception as e:
                print(f"Feed error ({url}): {e}")
    return headlines

def generate_post(headline, category):
    if category == "crypto":
        styles = [
            f"Crypto update:\n\n{headline}\n\nThis is why you stay watching the market. 👀",
            f"Just dropped in crypto:\n\n{headline}\n\nWhat's your take? 👇",
            f"If you're in Web3 you need to see this:\n\n{headline}",
            f"The market never sleeps:\n\n{headline}\n\nLike & Repost if you're paying attention.",
            f"This is moving fast:\n\n{headline}\n\nStay ahead. 🔥",
            f"Biggest crypto news right now:\n\n{headline}\n\nThoughts?",
        ]
    else:
        styles = [
            f"Dev world update:\n\n{headline}\n\nThis is worth your attention. 🛠️",
            f"Engineers, pay attention:\n\n{headline}\n\nThis changes how we build.",
            f"Just shipped / just happened in tech:\n\n{headline}\n\nWhat do you think? 👇",
            f"Nobody in your circle is talking about this:\n\n{headline}\n\nStart the conversation.",
            f"If you're building right now:\n\n{headline}\n\nThis is relevant. 🔥",
            f"Real talk for developers:\n\n{headline}\n\nLike & Repost.",
        ]

    post = random.choice(styles)
    return post[:280] if len(post) > 280 else post

def post_tweet():
    try:
        client = tweepy.Client(
            bearer_token=BEARER_TOKEN,
            consumer_key=API_KEY,
            consumer_secret=API_SECRET,
            access_token=ACCESS_TOKEN,
            access_token_secret=ACCESS_SECRET
        )

        headlines = fetch_news()

        # Alternate between crypto and dev
        category = random.choice(["crypto", "dev"])
        pool = headlines[category]

        if not pool:
            # Fallback to whichever has headlines
            pool = headlines["crypto"] + headlines["dev"]

        if not pool:
            print("No headlines found.")
            return

        headline = random.choice(pool)
        post = generate_post(headline, category)

        response = client.create_tweet(text=post)
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M')}] ✅ [{category.upper()}] Posted:")
        print(f"{post}\n")
        print(f"Tweet ID: {response.data['id']}\n")

    except Exception as e:
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M')}] ❌ Error: {e}\n")

# ============================================================
# SCHEDULE — 3 posts/day at peak WAT times
# ============================================================
schedule.every().day.at("08:00").do(post_tweet)
schedule.every().day.at("12:00").do(post_tweet)
schedule.every().day.at("18:00").do(post_tweet)

print("🤖 @comradeweb3 Bot is LIVE")
print("Topics: Crypto + Software Dev")
print("Scheduled: 8:00 AM | 12:00 PM | 6:00 PM (WAT)")
print("Press Ctrl+C to stop\n")

post_tweet()  # Post immediately on start

while True:
    schedule.run_pending()
    time.sleep(60)