# rag/ingest_docs.py
import os, json
from sentence_transformers import SentenceTransformer
import faiss, numpy as np

PLAYBOOK_DIR = 'rag/playbooks'
INDEX_FILE = 'rag/faiss.idx'
CHUNKS_FILE = 'rag/chunks.json'

model = SentenceTransformer('all-MiniLM-L6-v2')

chunks = []
for fname in os.listdir(PLAYBOOK_DIR):
    if not fname.endswith('.md'):
        continue
    with open(os.path.join(PLAYBOOK_DIR, fname), encoding='utf-8') as fh:
        text = fh.read().strip()
    # split into sentences/paragraphs
    parts = [p.strip() for p in text.split('\n\n') if p.strip()]
    for i, part in enumerate(parts):
        chunks.append({'id': f'{fname}_{i}', 'text': part, 'source': fname})

texts = [c['text'] for c in chunks]
if not texts:
    print("No playbooks found in", PLAYBOOK_DIR)
    exit(1)

embs = model.encode(texts, show_progress_bar=True)
d = embs.shape[1]
index = faiss.IndexFlatL2(d)
index.add(np.array(embs).astype('float32'))

os.makedirs('rag', exist_ok=True)
faiss.write_index(index, INDEX_FILE)
with open(CHUNKS_FILE, 'w', encoding='utf-8') as fh:
    json.dump(chunks, fh, ensure_ascii=False, indent=2)

print("Indexed", len(chunks), "playbook chunks")
