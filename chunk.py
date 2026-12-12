"""Split certwatch PDFs into chunks with metadata."""

import glob, json, os
import pymupdf

MAX_CHARS = 1200


def clean_pages(doc):
    pages = []
    for page in doc:
        lines = page.get_text().split("\n")
        keep = [l for l in lines
                if not l.startswith("SYNTHETIC DOCUMENT")
                and not (l.startswith("Page ") and l[5:].strip().isdigit())]
        pages.append("\n".join(keep).strip())
    return pages


def is_heading(line):
    first = line.split(" ")[0]
    return first.endswith(".") and first[:-1].isdigit() and len(line) < 120


def doc_type(path):
    name = os.path.basename(path).lower()
    if "_cert" in name:            return "cert"
    if "_audit" in name:           return "audit"
    if "_esg" in name:             return "esg"
    if "code_of_conduct" in name:  return "coc"
    return "unknown"


def chunk_text(text, max_chars=MAX_CHARS):
    paragraphs = [p.strip() for p in text.split("\n") if p.strip()]
    chunks, current = [], ""
    for p in paragraphs:
        if len(current) + len(p) + 1 <= max_chars:
            current = (current + "\n" + p).strip()
        else:
            if current:
                chunks.append(current)
            current = p
    if current:
        chunks.append(current)
    return chunks


def split_sections(text, carry=""):
    sections, heading, body = [], carry, []
    for line in [l.strip() for l in text.split("\n") if l.strip()]:
        if is_heading(line):
            if heading or body:
                sections.append((heading, "\n".join(body)))
            heading, body = line, []
        else:
            body.append(line)
    if heading or body:
        sections.append((heading, "\n".join(body)))
    return sections, heading


def chunk_cert(pages, meta):
    text = "\n".join(pages).strip()
    if not text:
        return []
    return [dict(meta, id=f"{meta['doc_id']}-c0", page=1,
                 section="certificate", text=text)]


def chunk_sections(pages, meta):
    chunks, carry = [], ""
    for page_num, page_text in enumerate(pages, start=1):
        sections, carry = split_sections(page_text, carry)
        for heading, body in sections:
            if not body.strip():
                continue
            text = f"{heading}\n{body}".strip() if heading else body.strip()
            for piece in chunk_text(text):
                chunks.append(dict(meta,
                                   id=f"{meta['doc_id']}-p{page_num}-{len(chunks)}",
                                   page=page_num, section=heading, text=piece))
    return chunks


CHUNKERS = {"cert": chunk_cert}
DEFAULT_CHUNKER = chunk_sections


if __name__ == "__main__":
    files = sorted(glob.glob("data/docs/*.pdf"))
    all_chunks, skipped = [], []

    for path in files:
        doc = pymupdf.open(path)
        pages = clean_pages(doc)
        doc.close()

        if sum(len(p) for p in pages) == 0:
            skipped.append(os.path.basename(path))
            continue

        doc_id = os.path.splitext(os.path.basename(path))[0]
        meta = {"doc_id": doc_id,
                "supplier_id": doc_id.split("_")[0],
                "doc_type": doc_type(path),
                "source": os.path.basename(path)}
        chunker = CHUNKERS.get(meta["doc_type"], DEFAULT_CHUNKER)
        all_chunks.extend(chunker(pages, meta))

    with open("data/chunks.json", "w") as f:
        json.dump(all_chunks, f, indent=1)

    from collections import Counter
    ids = [c["id"] for c in all_chunks]
    print(f"files: {len(files)}  chunks: {len(all_chunks)}  skipped: {len(skipped)}")
    print(f"duplicate ids: {len(ids) - len(set(ids))}")
    print(f"avg chars/chunk: {sum(len(c['text']) for c in all_chunks) // max(len(all_chunks), 1)}")
    print(Counter(c["doc_type"] for c in all_chunks))
