"""Turn results/thuas_knowledge_base.md into docs/thuas_chunks.md for rag.py.

rag.py splits text on blank lines, so here every chunk is written as one block
with no blank lines inside it, and each chunk starts with its page title,
section heading and URL so it still makes sense on its own.
"""
import re
from pathlib import Path

MAX_CHARS = 1500
SRC = Path("results/thuas_knowledge_base.md")
OUT = Path("docs/thuas_chunks.md")


def split_long(line, limit):
    """Split a very long line at sentence boundaries (hard cut as last resort)."""
    parts, cur = [], ""
    for s in re.split(r"(?<=[.!?])\s+", line):
        while len(s) > limit:
            parts.append(s[:limit]); s = s[limit:]
        if len(cur) + len(s) + 1 > limit and cur:
            parts.append(cur); cur = s
        else:
            cur = f"{cur} {s}".strip()
    if cur: parts.append(cur)
    return parts


def page_chunks(entry):
    lines = [l for l in entry.splitlines() if l.strip()]
    title = next((l[3:].strip() for l in lines if l.startswith("## ")), "")
    url = next((l[5:].strip() for l in lines if l.startswith("URL: ")), "")
    is_doc = title.startswith("Document:")
    meta = ("Language:", "Summary:", "URL:")
    body = [l for l in lines if not l.startswith("## ") and not l.startswith(("# PART", "# SECTION"))
            and not (l.startswith(meta) and not is_doc and not l.startswith("Summary:"))]
    if is_doc:  # one chunk per document entry; keep only the first 3 "linked from" pages
        out, linked = [], 0
        for l in body:
            if l.startswith("- "):
                linked += 1
                if linked > 3: continue
            out.append(l)
        return [f"{title}\n" + "\n".join(out)]

    chunks, heading, cur = [], "", []
    def flush():
        if cur and sum(len(x) for x in cur) > 40:
            head = f"{title}" + (f" | {heading}" if heading and heading != title else "")
            chunks.append(f"{head}\nURL: {url}\n" + "\n".join(cur))
        cur.clear()
    for l in body:
        if l.startswith("#"):
            flush(); heading = l.lstrip("#").strip(); continue
        for piece in (split_long(l, MAX_CHARS) if len(l) > MAX_CHARS else [l]):
            if sum(len(x) + 1 for x in cur) + len(piece) > MAX_CHARS: flush()
            cur.append(piece)
    flush()
    return chunks


text = SRC.read_text(encoding="utf-8")
entries = text.split("\n---\n")[1:]  # first piece is the table of contents
chunks = [c for e in entries for c in page_chunks(e)]
OUT.parent.mkdir(exist_ok=True)
OUT.write_text("\n\n".join(chunks) + "\n", encoding="utf-8")
print(f"{len(entries)} pages/documents -> {len(chunks)} chunks written to {OUT}")
