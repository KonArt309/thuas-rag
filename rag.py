import hashlib  # ADDED: used for the vector cache key below
import requests
import numpy as np
from pathlib import Path

OLLAMA = "http://localhost:11434"
EMBED_MODEL = "nomic-embed-text"
CHAT_MODEL = "qwen3:4b-instruct"


def embed(texts):
    r = requests.post(f"{OLLAMA}/api/embed", json={"model": EMBED_MODEL, "input": texts})
    return np.array(r.json()["embeddings"])


def ask_llm(prompt):
    r = requests.post(f"{OLLAMA}/api/chat", json={
        "model": CHAT_MODEL, "stream": False,
        "messages": [{"role": "user", "content": prompt}],
        # ADDED: 8k-token context window so 8 retrieved chunks are never cut off
        "options": {"num_ctx": 8192},
    })
    return r.json()["message"]["content"]

chunks = []
for file in Path("docs").glob("*.md"):
    chunks += [p.strip() for p in file.read_text(encoding="utf-8").split("\n\n") if p.strip()]


# ADDED: embed in batches of 64 and cache the vectors to disk.
# The knowledge base has ~30,000 chunks: one giant request is slow and fragile,
# and re-embedding on every start would take ~10+ minutes. The cache is rebuilt
# automatically whenever the chunks change (e.g. new files in docs/).
CACHE = Path("vectors.npy")
CACHE_KEY = Path("vectors.key")
key = EMBED_MODEL + "|search_document|" + hashlib.md5("\x00".join(chunks).encode()).hexdigest()
if CACHE.exists() and CACHE_KEY.exists() and CACHE_KEY.read_text() == key:
    chunk_vectors = np.load(CACHE)
else:
    batches = []
    for i in range(0, len(chunks), 64):
        # ADDED: nomic-embed-text is trained with task prefixes; documents get "search_document: "
        batches.append(embed(["search_document: " + c for c in chunks[i:i + 64]]))
        print(f"\rEmbedding chunks: {min(i + 64, len(chunks))}/{len(chunks)}", end="", flush=True)
    print()
    chunk_vectors = np.vstack(batches)
    np.save(CACHE, chunk_vectors)
    CACHE_KEY.write_text(key)
print(f"Indexed {len(chunks)} chunks\n")


def retrieve(question, k=8):  # CHANGED: k=3 -> k=8, more context for the model
    q = embed(["search_query: " + question])[0]  # ADDED: query prefix for nomic-embed-text
    scores = chunk_vectors @ q / (np.linalg.norm(chunk_vectors, axis=1) * np.linalg.norm(q))
    return [chunks[i] for i in np.argsort(scores)[::-1][:k]]


while True:
    question = input("Ask: ")
    context = "\n\n".join(retrieve(question))
    prompt = f"""Answer the question using ONLY the context below.
If the answer isn't in the context, say "I don't know".
Mention the URL of the page or document you used.

Context:
{context}

Question: {question}"""
    print("\n" + ask_llm(prompt) + "\n")
