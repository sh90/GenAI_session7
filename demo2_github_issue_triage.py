# demo2_github_triage.py
# Very popular use case in IT
# Get issues from a github repo -> classify it into category -> Identify severity
import os, json, requests, time
from utility.utils_workflow import llm_json
UA = os.getenv("USER_AGENT","Session7/1.0")

REPO = os.getenv("GH_REPO", "pallets/flask")  # override at runtime if you like


def fetch_issues(repo: str, n=10):
    url = f"https://api.github.com/repos/{repo}/issues?state=open&per_page={n}"
    r = requests.get(url, timeout=20, headers={"User-Agent": UA})
    r.raise_for_status()
    return [i for i in r.json() if "pull_request" not in i]

def triage(issue: dict) -> dict:
    prompt = f"""Classify GitHub issue into:
    - type: one of [bug, feature, question, docs, other]
    - severity: one of [low, medium, high] (consider user impact, reproducibility).
    Return JSON {{"type":"...", "severity":"...", "reason":"..."}}.

    Title: {issue['title']}
    Body: {issue.get('body','')[:3000]}"""
    return llm_json(prompt)

def owner_for(label_type: str) -> str:
    return {"bug":"@oncall-bugs","feature":"@pm-team","question":"@support","docs":"@tech-writers"}.get(label_type,"@triage")

def run():
    issues = fetch_issues(REPO, n=8)
    routed = []
    for it in issues:
        decision = triage(it)
        routed.append({
            "id": it["number"], "title": it["title"],
            "type": decision["type"], "severity": decision["severity"],
            "owner": owner_for(decision["type"]), "reason": decision.get("reason",""),
            "url": it["html_url"]
        })
        time.sleep(0.4)  # be polite
    print(json.dumps(routed, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    run()
