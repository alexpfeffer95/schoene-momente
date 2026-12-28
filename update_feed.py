import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime

# Beispiele für positive / ruhige RSS-Feeds (kannst du beliebig erweitern)
FEEDS = [
    ("Gute Nachrichten", "https://goodnews.eu/feed/"),
    ("Natur & Garten", "https://www.nabu.de/rss/aktuelles.xml"),
]

# Strenge Sperrliste: Alles, was diese Wörter enthält, wird sofort verworfen
BLOCKLIST = [
    "tod", "tot", "stirbt", "gestorben", "verstorben", "trauer", "beerdigung",
    "grab", "friedhof", "abschied", "krieg", "anschlag", "mord", "unfall",
    "opfer", "brand", "feuer", "krise", "streik", "politik", "afd", "cdu",
    "spd", "krank", "krebs", "diagnose", "verletzt", "katastrophe", "hochwasser",
    "myheritage", "ahnen", "stammbaum", "erinnerung", "damals"
]

FALLBACK_IMAGES = [
    "https://images.unsplash.com/photo-1490750967868-88aa4486c946?auto=format&fit=crop&w=900&q=80",
    "https://images.unsplash.com/photo-1474511320723-9a56873867b5?auto=format&fit=crop&w=900&q=80",
    "https://images.unsplash.com/photo-1509440159596-0249088772ff?auto=format&fit=crop&w=900&q=80",
    "https://images.unsplash.com/photo-1518791841217-8f162f1e1131?auto=format&fit=crop&w=900&q=80",
]

def clean_html(text):
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = re.sub(r"\s+", " ", text).strip()
    return text

def extract_image(item):
    # Suche nach media:content, enclosure oder <img src="...">
    for child in item:
        tag = child.tag.lower()
        if "enclosure" in tag or "content" in tag or "thumbnail" in tag:
            url = child.attrib.get("url")
            if url and url.startswith("http"):
                return url
    desc = item.findtext("description") or ""
    match = re.search(r'<img[^>]+src="([^"]+)"', desc)
    if match:
        return match.group(1)
    return None

def is_safe(title, text):
    combined = (title + " " + text).lower()
    return not any(word in combined for word in BLOCKLIST)

items = []
idx = 0

for category, url in FEEDS:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            root = ET.fromstring(resp.read())
        for entry in root.findall(".//item")[:8]:
            title = clean_html(entry.findtext("title"))
            text = clean_html(entry.findtext("description"))
            if not title or not is_safe(title, text):
                continue
            if len(text) > 260:
                text = text[:257].rsplit(" ", 1)[0] + "…"
            img = extract_image(entry) or FALLBACK_IMAGES[idx % len(FALLBACK_IMAGES)]
            items.append({
                "id": f"rss-{idx}",
                "category": "Gute News" if "Nachrichten" in category else "Natur & Tiere",
                "badge": category,
                "title": title,
                "text": text,
                "image": img,
                "date": datetime.now().strftime("%d.%m.%Y"),
            })
            idx += 1
    except Exception as e:
        print(f"Fehler bei {url}: {e}")

with open("feed.json", "w", encoding="utf-8") as f:
    json.dump(items, f, ensure_ascii=False, indent=2)

print(f"{len(items)} positive Beiträge in feed.json gespeichert.")
