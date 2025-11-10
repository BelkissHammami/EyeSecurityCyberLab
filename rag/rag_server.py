# rag/rag_server.py
from fastapi import FastAPI, HTTPException
from sentence_transformers import SentenceTransformer
import faiss, json, os, requests, typing

# Config
HUGGINGFACE_TOKEN = os.getenv("HUGGINGFACE_API_TOKEN")  # prefer this
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")  # optional local Ollama
HF_MODEL = os.getenv("HF_MODEL", "mistralai/Mistral-7B-Instruct")  # default HF model

PLAYBOOK_INDEX = 'rag/faiss.idx'
CHUNKS_FILE = 'rag/chunks.json'

# Basic checks
if not os.path.exists(PLAYBOOK_INDEX) or not os.path.exists(CHUNKS_FILE):
    raise RuntimeError("Run rag/ingest_docs.py first to create the index and chunks.json")

# Load retrieval model + index
model = SentenceTransformer('all-MiniLM-L6-v2')
index = faiss.read_index(PLAYBOOK_INDEX)
with open(CHUNKS_FILE, encoding='utf-8') as fh:
    chunks = json.load(fh)

app = FastAPI()

def retrieve(query: str, k: int = 3) -> typing.List[dict]:
    qv = model.encode([query]).astype('float32')
    D, I = index.search(qv, k)
    return [chunks[i] for i in I[0] if i < len(chunks)]

def call_hf_inference(prompt: str) -> str:
    """Call Hugging Face Inference API (requires HUGGINGFACE_API_TOKEN)."""
    if not HUGGINGFACE_TOKEN:
        raise RuntimeError("No Hugging Face token configured")
    api_url = f"https://api-inference.huggingface.co/models/{HF_MODEL}"
    headers = {"Authorization": f"Bearer {HUGGINGFACE_TOKEN}"}
    payload = {"inputs": prompt, "options": {"wait_for_model": True}}
    resp = requests.post(api_url, headers=headers, json=payload, timeout=60)
    if resp.status_code != 200:
        raise RuntimeError(f"HF API error {resp.status_code}: {resp.text}")
    data = resp.json()
    # HF returns different shapes for different models; handle common cases
    if isinstance(data, dict) and "error" in data:
        raise RuntimeError(f"HF error: {data['error']}")
    # Many HF inference endpoints return list of generation dicts
    if isinstance(data, list) and len(data) > 0:
        # try common keys
        if isinstance(data[0], dict):
            for key in ("generated_text", "text", "content"):
                if key in data[0]:
                    return data[0][key]
        # else fallback to string join
        return str(data[0])
    # fallback
    return str(data)

def call_ollama(prompt: str, model_name: str = "llama3") -> str:
    """Call local Ollama endpoint if running (http://localhost:11434)."""
    url = f"{OLLAMA_URL}/api/generate"
    payload = {"model": model_name, "prompt": prompt}
    try:
        r = requests.post(url, json=payload, timeout=30)
        if r.status_code == 200:
            j = r.json()
            # Ollama may return different shapes; common field: 'response' or 'text'
            if "response" in j:
                return j["response"]
            if "text" in j:
                return j["text"]
            return json.dumps(j)
        else:
            raise RuntimeError(f"Ollama error {r.status_code}: {r.text}")
    except Exception as e:
        raise RuntimeError(f"Ollama call failed: {e}")

@app.post("/assistant")
def assistant(payload: dict):
    """
    payload: {"question": "...", "k": 4}
    """
    question = payload.get("question", "")
    if not question:
        raise HTTPException(400, "Missing 'question' in payload")
    k = int(payload.get("k", 4))

    # Retrieval
    context_chunks = retrieve(question, k=k)
    context_text = "\n\n".join([c['text'] for c in context_chunks])

    # Build prompt
    prompt = (
        "You are a helpful security assistant. Use the context below (playbook snippets) to answer the question. "
        "Cite which playbook sources you used.\n\n"
        f"Context:\n{context_text}\n\nQuestion: {question}\n\nAnswer:"
    )

    # 1) Try Hugging Face Inference if token present
    if HUGGINGFACE_TOKEN:
        try:
            answer = call_hf_inference(prompt)
            sources = [c['source'] for c in context_chunks]
            return {"answer": answer.strip(), "sources": sources, "backend": "huggingface"}
        except Exception as e:
            # log error server-side (not shown here); fallback below
            pass

    # 2) Try local Ollama if reachable
    try:
        answer = call_ollama(prompt)
        sources = [c['source'] for c in context_chunks]
        return {"answer": answer.strip(), "sources": sources, "backend": "ollama"}
    except Exception:
        # fallback to retrieval-only
        pass

    # 3) Retrieval-only fallback
    answer = "Retrieved playbook snippets:\n\n"
    for c in context_chunks:
        excerpt = c['text'][:400].replace("\n", " ")
        answer += f"- {c['source']}: {excerpt}...\n\n"
    answer += "Set HUGGINGFACE_API_TOKEN (or run Ollama locally) to get a generated answer."
    sources = [c['source'] for c in context_chunks]
    return {"answer": answer, "sources": sources, "backend": "retrieval_only"}
