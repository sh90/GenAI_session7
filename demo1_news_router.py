# demo1_news_router.py
# Workflow:
# Get News article -> Identify main topic -> Assign severity -> If severity is high send email

import os, json, feedparser, requests
from utility.utils_workflow import llm_json
import newspaper, trafilatura

FEED = "http://feeds.bbci.co.uk/news/rss.xml"
UA = os.getenv("USER_AGENT","Session7/1.0")

def get_article_text(url: str) -> str:
    try:
        art = newspaper.Article(url)
        art.download(); art.parse()
        if art.text.strip(): return art.text.strip()
    except Exception: pass
    try:
        html = requests.get(url, timeout=15, headers={"User-Agent": UA}).text
        txt = trafilatura.extract(html) or ""
        return txt.strip()
    except Exception:
        return ""


def fetch_feed_items(limit=6):
    f = feedparser.parse(FEED)
    return list(f.entries)[:limit]

def classify(title: str, text: str) -> dict:
    prompt = f"""Classify the news into one main topic from:
    [politics, business, markets, technology, science, sports, world, health, other].
    Also set a priority: 'high' if time-sensitive/impactful for execs, else 'normal'.
    Return JSON.

    Title: {title}
    Text: \"\"\"{text[:5000]}\"\"\""""
    return llm_json(prompt)

def run():
    out = []
    for it in fetch_feed_items():
        url = it.get("link",""); title = it.get("title","")
        txt = get_article_text(url)
        if not txt: continue
        label = classify(title, txt)

        # Branching
        companies = []
        if label["topic"] in {"business","markets","technology"}:
            ner = llm_json(f"Extract company names from:\n{txt[:4000]}\nReturn JSON {{\"companies\":[...]}}")
            companies = sorted(set(ner.get("companies",[])))

        summary = llm_json(f"Summarize in 5 bullets, neutral:\n{txt[:4000]}")
        out.append({
            "title": title, "url": url, "topic": label["topic"], "priority": label["priority"],
            "companies": companies, "summary": summary
        })

        print(json.dumps(out, indent=2, ensure_ascii=False))
        send_email  = ""
        if label["priority"].lower() == "high":
            content = { "title": title, "url": url, "topic": label["topic"], "priority": label["priority"],
            "companies": companies, "summary": summary}
            send_email  = llm_json(f"Draft an email for high priority news {content}", )
        # connect to gmail and send email
        print(send_email)


if __name__ == "__main__":
    run()
