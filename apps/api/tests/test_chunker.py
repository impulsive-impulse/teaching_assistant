from app.services.chunker import build_hierarchical_chunks


def test_build_hierarchical_chunks_preserves_page_metadata():
    chunks = build_hierarchical_chunks(
        "book-1",
        [
            {
                "page_number": 7,
                "text": "Alpha beta gamma.\n\nDelta epsilon zeta.",
                "metadata": {},
            }
        ],
    )

    assert chunks
    assert chunks[0]["page_start"] == 7
    assert chunks[0]["parent_id"] == "book-1:p7:parent"
    assert chunks[0]["token_estimate"] > 0

