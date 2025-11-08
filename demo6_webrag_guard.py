# demo6_webrag_guard.py
# Web RAg use case
# Using only the given pages get the user query answered
# Workflow
# Fetch content from URL -> Find the answers to user question
from langchain_openai import ChatOpenAI
from langchain_community.document_loaders import WebBaseLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from utility.utils_workflow import llm_json
import json

LLM = ChatOpenAI(model="gpt-4o", temperature=0)

URLS = [
  "https://www.mongodb.com/docs/atlas/atlas-vector-search/",
  "https://python.langchain.com/docs/expression_language/",
  "https://opentelemetry.io/docs/what-is-opentelemetry/"
]

def load_chunks(urls):
    docs=[]
    for u in urls:
        ds = WebBaseLoader(u).load()
        docs += ds
    splitter = RecursiveCharacterTextSplitter(chunk_size=1500, chunk_overlap=200)
    return [{"url": d.metadata.get("source", ""), "text": c.page_content}
            for d in docs for c in splitter.create_documents([d.page_content])]

def answer_with_citations(q: str, chunks: list[dict]):
    top = chunks[:8]  # naïve top-k; you can add keyword scoring
    ctx = "\n\n".join([f"[{i+1}] {c['url']}\n{c['text'][:1000]}" for i,c in enumerate(top,1)])
    prompt = f"""Answer the question ONLY using evidence below. 6–10 sentences, then bullet key points.
    Add sources section mapping [n] → URL. Also output a confidence 0–1.

    Question: {q}

    Evidence:
    {ctx}

    Return JSON:
    {{"answer":"...", "bullets":["..."], "confidence": 0.0, "sources": ["url1","url2",...]}}
    """
    return llm_json(prompt, model="gpt-4o")

def run():
    chunks = load_chunks(URLS)
    q = "What is a practical way to log and trace LLM apps in production?"
    res = answer_with_citations(q, chunks)
    # Guard: if confidence < 0.55, suggest search fallback
    if float(res.get("confidence",0)) < 0.55:
        res["note"] = "Confidence low — consider searching for 'LangSmith tracing' or 'OpenTelemetry LLM'."
    print(json.dumps(res, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    run()
