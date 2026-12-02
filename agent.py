"""Trending news agent.

Finds today's top trending topics (Google Trends), gathers recent headlines
(Google News RSS), and asks a free Gemini model to write an original article
in each configured language. Articles are saved as JSON in content/<lang>/.
build.py turns them into the website.

Needs env var GEMINI_API_KEY (free key from aistudio.google.com).
"""
import datetime
import hashlib
import json
import os
import re
import sys
import time
import urllib.parse

import feedparser
import requests

ROOT = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(ROOT, "config.json"), encoding="utf-8") as f:
    CFG = json.load(f)
CONTENT = os.path.join(ROOT, "content")
STATE = os.path.join(ROOT, "data", "published.json")
UA = {"User-Agent": "Mozilla/5.0 (TrendyNewsBot)"}


def slugify(text):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60]
    return s or "story-" + hashlib.md5(text.encode()).hexdigest()[:8]


def load_state():
    if os.path.exists(STATE):
        with open(STATE, encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_state(state):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)


def trending_topics():
    """Return trending searches across regions, highest traffic first."""
    scored = {}
    for geo in CFG["trend_regions"]:
        url = f"https://trends.google.com/trending/rss?geo={geo}"
        try:
            feed = feedparser.parse(requests.get(url, headers=UA, timeout=30).content)
        except requests.RequestException as e:
            print(f"Trends fetch failed for {geo}: {e}")
            continue
        for e in feed.entries:
            traffic = int(re.sub(r"[^0-9]", "", e.get("ht_approx_traffic", "0")) or 0)
            key = e.title.strip().lower()
            if key not in scored or traffic > scored[key][0]:
                scored[key] = (traffic, e.title.strip())
    return [t for _, t in sorted(scored.values(), reverse=True)]


def news_context(topic):
    q = urllib.parse.quote(topic)
    url = f"https://news.google.com/rss/search?q={q}&hl=en-IN&gl=IN&ceid=IN:en"
    feed = feedparser.parse(requests.get(url, headers=UA, timeout=30).content)
    items = []
    for e in feed.entries[:8]:
        src = e.get("source", {})
        items.append({
            "title": e.title,
            "link": e.link,
            "source": src.get("title", "") if isinstance(src, dict) else "",
            "published": e.get("published", ""),
        })
    return items


def gemini(prompt):
    key = os.environ["GEMINI_API_KEY"]
    model = CFG["gemini_model"]
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.6},
    }
    for attempt in range(4):
        r = requests.post(url, json=body, timeout=120)
        if r.status_code == 429 or r.status_code >= 500:
            wait = 30 * (attempt + 1)
            print(f"Gemini busy ({r.status_code}), waiting {wait}s")
            time.sleep(wait)
            continue
        r.raise_for_status()
        text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
        return json.loads(text)
    raise RuntimeError("Gemini kept refusing (free-tier limit reached?)")


PROMPT = """You are a careful news writer for the website "{site}".
Write an ORIGINAL news explainer in {lang} about the trending topic: "{topic}".

Recent headlines (your only source of facts):
{headlines}

FACT RULES
- Use only facts supported by these headlines. Never invent quotes, numbers, names or events.
- If details are unclear, say what is known and what is not yet confirmed.
- Do not copy sentences from the headlines; write in your own words.
- Write natural, fluent {lang} for ordinary readers (not a word-for-word translation).

HEADLINE RULES (honest curiosity: make people want to read, never trick them)
- Lead with the most surprising CONCRETE detail (a number, a name, a contrast, a consequence).
- Leave one honest open question that the article clearly answers in its first section.
- Specific beats vague: "Why 40,000 fans waited 9 hours outside a stadium" not "You won't believe this".
- Under 75 characters. No ALL CAPS, no "shocking", "you won't believe", "must see", no fake urgency.
- The headline must never promise anything the article does not deliver.

READABILITY RULES
- Simple everyday words, as if explaining to a smart 14-year-old.
- Sentences under 20 words. Paragraphs of 1-3 sentences.
- 450-700 words, 3-5 sections with short, clear headings.
- First section answers the headline's question directly.

Return JSON only, in this shape:
{{"kicker": "2-4 word label above the headline, e.g. 'Cricket' or 'What happened'",
  "title": "...",
  "description": "one-sentence teaser under 155 characters that adds a new detail",
  "tldr": ["3 short bullet points: the key facts in under 15 words each"],
  "category": "exactly one of: world, india, sports, entertainment, tech, lifestyle, fashion, science",
  "tags": ["3 to 6 short tags"],
  "sections": [{{"heading": "...", "paragraphs": ["...", "..."]}}]}}"""


def write_article(topic, slug, lang_code, lang, sources, date):
    headlines = "\n".join(f"- {s['title']} ({s['source']}, {s['published']})" for s in sources)
    data = gemini(PROMPT.format(site=CFG["site_name"], lang=lang["name"], topic=topic, headlines=headlines))
    cats = {"world", "india", "sports", "entertainment", "tech", "lifestyle", "fashion", "science"}
    category = str(data.get("category", "world")).strip().lower()
    category = category if category in cats else "world"
    article = {
        "topic": topic,
        "slug": slug,
        "lang": lang_code,
        "date": date,
        "kicker": data.get("kicker", "").strip(),
        "title": data["title"].strip(),
        "description": data["description"].strip(),
        "tldr": data.get("tldr", [])[:4],
        "tags": data.get("tags", [])[:6],
        "category": category,
        "sections": data["sections"],
        "sources": [{"title": s["title"], "link": s["link"], "source": s["source"]} for s in sources[:5]],
    }
    out_dir = os.path.join(CONTENT, lang_code)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, f"{slug}.json"), "w", encoding="utf-8") as f:
        json.dump(article, f, ensure_ascii=False, indent=1)
    print(f"  wrote {lang_code}: {article['title']}")


def main():
    if not os.environ.get("GEMINI_API_KEY"):
        sys.exit("GEMINI_API_KEY is not set")
    state = load_state()
    now = datetime.datetime.now(datetime.timezone.utc)
    cutoff = now - datetime.timedelta(days=CFG["skip_days"])
    done = 0
    for topic in trending_topics():
        if done >= CFG["topics_per_run"]:
            break
        key = topic.lower()
        if key in state and datetime.datetime.fromisoformat(state[key]) > cutoff:
            continue
        sources = news_context(topic)
        if len(sources) < 2:
            print(f"Skipping '{topic}': not enough news coverage")
            continue
        slug = f"{now:%Y-%m-%d}-{slugify(topic)}"
        print(f"Topic: {topic}")
        ok = False
        for code, lang in CFG["languages"].items():
            try:
                write_article(topic, slug, code, lang, sources, now.isoformat(timespec="minutes"))
                ok = True
            except Exception as e:  # keep going with other languages
                print(f"  {code} failed: {e}")
            time.sleep(5)  # stay gentle with the free tier
        if ok:
            state[key] = now.isoformat()
            done += 1
    save_state(state)
    print(f"Done: {done} new topic(s)")


if __name__ == "__main__":
    main()
