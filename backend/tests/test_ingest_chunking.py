from app.ingest import chunk_text


def test_chunk_text_overlap() -> None:
    text = "a" * 1200
    chunks = chunk_text(text=text, chunk_size=500, overlap=100)

    assert len(chunks) >= 3
    assert len(chunks[0]) == 500
    assert chunks[0][-100:] == chunks[1][:100]
