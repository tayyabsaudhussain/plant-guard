import re


def chunk_text(text: str, max_chars: int = 900, overlap: int = 150) -> list[str]:
    """Split on paragraphs, pack them into chunks of ~max_chars, overlap the tail."""
    text = re.sub(r"\r\n?", "\n", text).strip()
    if not text:
        return []
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]

    pieces: list[str] = []
    for p in paragraphs:
        while len(p) > max_chars:  # very long paragraph: hard split on sentence/space
            cut = p.rfind(". ", 0, max_chars)
            if cut > max_chars // 2:
                cut += 1
            else:
                space = p.rfind(" ", 0, max_chars)
                cut = space if space > 0 else max_chars
            pieces.append(p[:cut].strip())
            p = p[cut:].strip()
        if p:
            pieces.append(p)

    chunks: list[str] = []
    current = ""
    for piece in pieces:
        if current and len(current) + len(piece) + 2 > max_chars:
            chunks.append(current)
            tail = current[-overlap:]
            space = tail.find(" ")
            carried = (tail[space + 1 :] if space != -1 else tail) + "\n\n" + piece
            current = carried if len(carried) <= max_chars else piece
        else:
            current = f"{current}\n\n{piece}" if current else piece
    if current:
        chunks.append(current)
    return chunks
