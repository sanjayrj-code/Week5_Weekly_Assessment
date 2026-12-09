import json
from src.ingestion import pipeline


def run_test(tmp_path, folder_name, content, updated_content=None):
    data_dir = pipeline.ROOT / folder_name
    data_dir.mkdir(exist_ok=True)
    document = data_dir / "sample.html"
    document.write_text(content, encoding="utf-8")

    old_manifest = pipeline.MANIFEST_PATH
    old_index = pipeline.INDEX_PATH
    pipeline.MANIFEST_PATH = tmp_path / "hashes.json"
    pipeline.INDEX_PATH = tmp_path / "index.json"

    try:
        first = pipeline.ingest_documents(data_dir)

        if updated_content is None:
            second = pipeline.ingest_documents(data_dir)
            return first, second

        document.write_text(updated_content, encoding="utf-8")
        changed = pipeline.ingest_documents(data_dir)
        return first, changed
    finally:
        pipeline.MANIFEST_PATH = old_manifest
        pipeline.INDEX_PATH = old_index
        document.unlink(missing_ok=True)
        data_dir.rmdir()


def test_new_document_is_ingested(tmp_path):
    first, _ = run_test(
        tmp_path, "test_temp_new",
        "<p>New employee document.</p>"
    )
    assert len(first) > 0


def test_unchanged_document_is_skipped(tmp_path):
    first, second = run_test(
        tmp_path, "test_temp_unchanged",
        "<p>Unchanged employee document.</p>"
    )
    assert len(first) == len(second)


def test_changed_document_is_reprocessed(tmp_path):
    first, changed = run_test(
        tmp_path, "test_temp_changed",
        "<p>Original employee document.</p>",
        "<p>Updated employee document.</p>"
    )
    assert len(first) > 0
    assert any("Updated" in chunk["text"] for chunk in changed)
