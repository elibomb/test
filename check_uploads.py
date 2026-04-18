import pickle
from googleapiclient.discovery import build

token_file = r"C:\temp\ai_video_factory\config\youtube_token.json"
with open(token_file, "rb") as f:
    creds = pickle.load(f)

youtube = build("youtube", "v3", credentials=creds)

# Get channel's uploads playlist
channels = youtube.channels().list(
    part="contentDetails",
    mine=True
).execute()

uploads_id = channels["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]

# List videos from uploads playlist
resp = youtube.playlistItems().list(
    part="snippet",
    playlistId=uploads_id,
    maxResults=5
).execute()

items = resp.get("items", [])
if not items:
    print("No videos found.")
else:
    for v in items:
        s = v["snippet"]
        print(f"Title: {s['title']}")
        print(f"Video ID: {s.get('resourceId', {}).get('videoId', 'N/A')}")
        print(f"Published: {s['publishedAt']}")
        print()
