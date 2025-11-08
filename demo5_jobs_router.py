# demo5_jobs_router.py
# Get job opening data from agolia -> Generate outreach message
import os, json, requests, re
from utility.utils_workflow import llm_json
UA = os.getenv("USER_AGENT","Session7/1.0")


def hn_jobs(query="python", pages=1):
    out=[]
    for p in range(pages):
        url=f"https://hn.algolia.com/api/v1/search?tags=job&query={query}&page={p}"
        r = requests.get(url, timeout=15, headers={"User-Agent": UA}); r.raise_for_status()
        data = r.json()
        out.extend(data.get("hits",[]))
    return out

def parse_loc(title: str) -> str:
    m = re.search(r"(remote|hybrid|onsite)", title, flags=re.I)
    return (m.group(1).lower() if m else "unspecified")

def run():
    hits = hn_jobs("python data", pages=1)[:20]
    routed = {"remote":[], "onsite":[], "hybrid":[], "unspecified":[]}
    for h in hits:
        title = h.get("title","")
        loc = parse_loc(title)
        routed[loc].append({"title": title, "url": h.get("url") or h.get("story_url")})

    # Outreach copy for “remote”
    prompt = f"""Create a 3-message outreach for these remote Python/data jobs.
    Keep crisp, respectful, and reference open-source portfolio. JSON {{"messages":["...","...","..."]}}
    Jobs:\n{json.dumps(routed["remote"][:5], ensure_ascii=False)}"""
    outreach = llm_json(prompt)

    out = {"buckets": routed, "remote_sequence": outreach.get("messages",[])}
    print(json.dumps(out, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    run()
