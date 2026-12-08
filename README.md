# THUAS RAG

A local question-answering chatbot for The Hague University of Applied Sciences (THUAS).
It answers questions in English and Dutch using text crawled from www.thuas.com and
www.dehaagsehogeschool.nl, and cites the page or PDF it used.

## What it needs

- **Python 3.9+** with `requests` and `numpy`
- **[Ollama](https://ollama.com)**, running, with two models:
  - `nomic-embed-text`: turns text into vectors (search)
  - `qwen3:4b-instruct`: writes the answers
- About 4 GB free RAM and 3 GB disk for the models

## Setup

```bash
pip install -r requirements.txt
ollama pull nomic-embed-text
ollama pull qwen3:4b-instruct
```

## Run

```bash
python3 rag.py
```

Type a question after `Ask:` and press Enter. Ctrl+C quits.

**The first run embeds about 30,000 chunks and takes roughly 25 minutes** (Apple M2). The vectors are
saved to `vectors.npy`, so later runs start in seconds. They are rebuilt automatically when `docs/` changes.

Example questions:

- `What are the admission requirements for Applied Computer Science?`
- `Where can I find the exam regulations (OER) for Accountancy?`
- `Hoeveel jaar duurt de opleiding Pedagogiek?`

## How it works

1. `rag.py` reads every `.md` file in `docs/` and splits it into chunks at blank lines.
2. Each chunk is embedded with `nomic-embed-text` and cached.
3. For each question, the 8 most similar chunks (cosine similarity) are sent to `qwen3:4b-instruct`,
   which answers only from that context and names its source URL, or says "I don't know".

## Files

| Path | Contents |
|---|---|
| `rag.py` | The chatbot |
| `prepare_docs.py` | Rebuilds `docs/thuas_chunks.md` from the knowledge base |
| `docs/thuas_chunks.md` | 30,131 ready-made chunks (title + URL + text each) |
| `results/thuas_knowledge_base.md` | Full crawl: English site, Dutch site, index of 1,012 PDFs |
| `results/thuas_pages.json` | The same pages as JSON |
| `results/thuas_documents.json` | The PDF index as JSON |

## Limits

- The data is a snapshot from 5 December 2026; dates such as open days will go out of date.
- PDF contents (e.g. exam regulations) are not included. The bot can point to a PDF and give its link,
  but cannot answer from inside it.
- It answers each question on its own and keeps no chat history.
