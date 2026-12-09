
import json
import hashlib

from datetime import datetime, timezone
from pathlib import Path

from src.ingestion.loader import load_document


ROOT = Path(__file__).resolve().parents[2]

MANIFEST_PATH = ROOT / "results" / "document_hashes.json"
INDEX_PATH = ROOT / "results" / "indexed_chunks.json"


def calculate_hash(file_path):
    """Calculate SHA-256 hash of a document."""
    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:
        for block in iter(lambda: file.read(4096), b""):
            sha256.update(block)

    return sha256.hexdigest()


def load_manifest():
    """Load previously indexed document hashes."""
    if MANIFEST_PATH.exists():
        with open(MANIFEST_PATH, "r", encoding="utf-8") as file:
            return json.load(file)

    return {}


def save_manifest(manifest):
    """Save document hashes."""
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)

    with open(MANIFEST_PATH, "w", encoding="utf-8") as file:
        json.dump(manifest, file, indent=4)


def load_index():
    """Load persistent chunks grouped by source file."""
    if INDEX_PATH.exists():
        with open(INDEX_PATH, "r", encoding="utf-8") as file:
            return json.load(file)

    return {}


def save_index(index):
    """Save all indexed document chunks."""
    INDEX_PATH.parent.mkdir(parents=True, exist_ok=True)

    with open(INDEX_PATH, "w", encoding="utf-8") as file:
        json.dump(index, file, indent=4, ensure_ascii=False)


def split_text(text, chunk_size=500, overlap=100):
    """Split text into overlapping chunks."""
    words = text.split()

    if not words:
        return []

    chunks = []
    start = 0

    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunks.append(" ".join(words[start:end]))

        if end == len(words):
            break

        start = end - overlap

    return chunks


def get_allowed_roles(source):
    """Assign document access permissions."""
    if source == "HR-310_Parental_Leave.pdf":
        return ["hr"]

    return ["employee", "hr", "manager"]


def process_document(file_path):
    """Load, chunk and attach enterprise metadata."""
    file_path = Path(file_path)
    records = load_document(file_path)

    created_date = datetime.fromtimestamp(
        file_path.stat().st_ctime,
        tz=timezone.utc
    ).isoformat()

    processed_chunks = []

    for record in records:
        chunks = split_text(record["text"])

        for chunk_number, chunk in enumerate(chunks, start=1):
            processed_chunks.append({
                "text": chunk,
                "metadata": {
                    "source": record["source"],
                    "page_or_section": record["page_or_section"],
                    "chunk_number": chunk_number,
                    "created_date": created_date,
                    "last_synced_at": datetime.now(
                        timezone.utc
                    ).isoformat(),
                    "allowed_roles": get_allowed_roles(
                        record["source"]
                    )
                }
            })

    return processed_chunks


def ingest_documents(data_dir=None):
    """Incrementally ingest documents and retain all indexed chunks."""
    if data_dir is None:
        data_dir = ROOT / "data"

    data_dir = Path(data_dir)

    manifest = load_manifest()
    index = load_index()

    files = sorted([
        file for file in data_dir.rglob("*")
        if file.is_file()
        and file.suffix.lower() in [
            ".pdf", ".docx", ".xlsx", ".xlsm", ".html", ".htm"
        ]
    ])

    indexed = 0
    skipped = 0
    changed = 0
    restored = 0
    processed_count = 0

    for file_path in files:
        relative_path = str(file_path.relative_to(ROOT))
        file_hash = calculate_hash(file_path)

        previous_hash = manifest.get(relative_path)

        # Skip only when both hash and stored chunks exist.
        if previous_hash == file_hash and relative_path in index:
            print(f"SKIPPED: {file_path.name}")
            skipped += 1
            continue

        if previous_hash is None:
            print(f"NEW: {file_path.name}")
            indexed += 1

        elif previous_hash == file_hash:
            print(f"RESTORE INDEX: {file_path.name}")
            restored += 1

        else:
            print(f"CHANGED: {file_path.name}")
            changed += 1

        # Process the document.
        chunks = process_document(file_path)

        # Add or replace this document's chunks.
        index[relative_path] = chunks
        manifest[relative_path] = file_hash

        processed_count += len(chunks)

    # Save the complete index and hash manifest.
    save_index(index)
    save_manifest(manifest)

    # Return all chunks, including unchanged documents.
    all_chunks = []

    for document_chunks in index.values():
        all_chunks.extend(document_chunks)

    print("\nINGESTION SUMMARY")
    print("New files:", indexed)
    print("Restored files:", restored)
    print("Changed files:", changed)
    print("Unchanged files:", skipped)
    print("Chunks processed this run:", processed_count)
    print("Total indexed chunks:", len(all_chunks))

    return all_chunks
