# Connector Integration Design

## Proposed connector
Google Drive document connector (sandbox design; no live external connection).

## Synchronization schedule
- Run an initial full synchronization.
- Run incremental synchronization every 15 minutes.
- Retrieve documents updated since the previous successful synchronization.
- Record the synchronization timestamp as `last_synced_at`.

## Incremental processing
1. Retrieve document metadata and content.
2. Calculate a SHA-256 content hash.
3. Compare the hash with the stored document manifest.
4. Skip unchanged documents.
5. Reprocess changed documents and replace their indexed chunks.
6. Add newly discovered documents to the index.
7. Record the new hash and synchronization timestamp.

## Metadata and access control
Each indexed chunk stores:
- source
- page_or_section
- chunk_number
- created_date
- last_synced_at
- allowed_roles

The connector preserves source permissions by mapping document access groups to application roles such as employee, HR, and manager. Documents are filtered by role before their content is returned.

## Reliability and security
- Use read-only access wherever possible.
- Store connector credentials in environment variables or a secrets manager.
- Do not commit credentials to Git.
- Log synchronization errors and retry failed documents.
- Update the synchronization checkpoint only after successful processing.

## Implementation status
This is a documented connector integration design. A live Google Drive connection has not been configured.
