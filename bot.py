import tweepy
import pandas as pd
import instaloader
import openai
import time
import os
from datetime import datetime
from dotenv import load_dotenv

# Anahtarları yükle
load_dotenv()

client = tweepy.Client(
    bearer_token=os.getenv("BEARER_TOKEN"),
    consumer_key=os.getenv("CONSUMER_KEY"),
    consumer_secret=os.getenv("CONSUMER_SECRET"),
    access_token=os.getenv("ACCESS_TOKEN"),
    access_token_secret=os.getenv("ACCESS_SECRET"),
    wait_on_rate_limit=True
)

L = instaloader.Instaloader()

# CSV'yi oku
df = pd.read_csv("celebs.csv")

# Önceki takip durumlarını saklayacağımız dosya
FOLLOW_FILE = "follows.json"

import json
def load_previous():
    if os.path.exists(FOLLOW_FILE):
        with open(FOLLOW_FILE, "r") as f:
            return json.load(f)
    return {}

def save_previous(data):
    with open(FOLLOW_FILE, "w") as f:
        json.dump(data, f)

previous = load_previous()

def post_tweet(text, image_path=None):
    if image_path and os.path.exists(image_path):
        media = client.media_upload(image_path)
        client.create_tweet(text=text, media_ids=[media.media_id])
    else:
        client.create_tweet(text=text)
    print(f"{datetime.now()} → POST ATILDI: {text[:50]}...")

def check_celebs():
    print(f"\n{datetime.now()} → Tarama başladı...")
    for index, row in df.iterrows():
        name = row["Name"]
        x_handle = row["X_Handle"]
        ig_handle = row["IG_Handle"]
        
        try:
            user = client.get_user(username=x_handle)
            if not user.data:
                continue
            user_id = str(user.data.id)
            
            # Şu anki following listesi
            following = set()
            for page in tweepy.Paginator(client.get_users_following, id=user_id, max_results=1000):
                for u in page.data or []:
                    following.add(str(u.id))
            
            old = previous.get(user_id, set())
            new_follows = following - old
            unfollows = old - following
            
            # Yeni takip
            for new_id in new_follows:
                target = client.get_user(id=new_id)
                target_name = target.data.username if target.data else "someone"
                prompt = f"{name} just followed @{target_name}! Make a super viral X post with emojis, drama, and #WorldCelebAlert"
                response = openai.ChatCompletion.create(model="gpt-3.5-turbo", messages=[{"role":"user","content":prompt}], max_tokens=200)
                tweet = response.choices[0].message.content
                post_tweet(tweet)
            
            # Unfollow
            for lost_id in unfollows:
                prompt = f"{name} just UNFOLLOWED someone! Create dramatic viral X post with #WorldCelebAlert"
                response = openai.ChatCompletion.create(model="gpt-3.5-turbo", messages=[{"role":"user","content":prompt}], max_tokens=200)
                tweet = response.choices[0].message.content
                post_tweet(tweet)
            
            previous[user_id] = following
            save_previous(previous)
            
        except Exception as e:
            print(f"Hata {name}: {e}")
        
        time.sleep(3)  # API’yi yorma

# İlk çalıştırma + her 15 dakikada bir
check_celebs()
while True:
    time.sleep(900)  # 15 dakika
    check_celebs()