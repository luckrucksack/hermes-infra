# Direct Upload to Google Drive via Python API Client

When Composio MCP tools can't upload local files (they require S3 keys from
prior download operations), fall back to the Google Drive API Python client
with direct OAuth.

## Prerequisites

- `google-api-python-client`, `google-auth-oauthlib`, `google-auth-httplib2` installed
- `~/.hermes/google_client_secret.json` — OAuth client ID/secret (see Hub for setup)
- The Drive folder ID to upload into

## Script Pattern

```python
#!/usr/bin/env python3
import os, pickle
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = ['https://www.googleapis.com/auth/drive.file']
CREDENTIALS_FILE = os.path.expanduser('~/.hermes/google_client_secret.json')
TOKEN_FILE = os.path.expanduser('~/.hermes/google_drive_token.pickle')
FOLDER_ID = '<drive_folder_id>'

def auth():
    creds = None
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, 'rb') as f:
            creds = pickle.load(f)
    if creds and creds.valid:
        return creds
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        with open(TOKEN_FILE, 'wb') as f:
            pickle.dump(creds, f)
        return creds
    flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
    creds = flow.run_local_server(port=8899, open_browser=True)
    with open(TOKEN_FILE, 'wb') as f:
        pickle.dump(creds, f)
    return creds

service = build('drive', 'v3', credentials=auth())

# For each local PDF:
for fname in os.listdir(batch_dir):
    fpath = os.path.join(batch_dir, fname)
    
    # Skip if already exists in Drive folder
    q = f"name='{fname}' and '{FOLDER_ID}' in parents and trashed=false"
    if service.files().list(q=q, fields='files(id)').execute().get('files', []):
        continue  # skip duplicate
    
    media = MediaFileUpload(fpath, mimetype='application/pdf', resumable=True)
    service.files().create(
        body={'name': fname, 'parents': [FOLDER_ID]},
        media_body=media, fields='id'
    ).execute()
    os.remove(fpath)  # delete local after success
```

## OAuth Flow

`run_local_server(port=8899, open_browser=True)` opens the default browser.
User approves, redirect hits localhost:8899, token is pickled for reuse.
Subsequent runs refresh silently from the pickle.

If the browser doesn't open (headless), kill the process and use `rclone`:
```bash
rclone authorize drive --auth-no-open-browser <client_id> <client_secret>
```

## Key Pitfalls

- **Delete after upload**: Disk fills fast. `os.remove()` immediately after
  each successful upload, don't batch deletes.
- **Skip duplicates**: Check for existing files before uploading — Drive allows
  duplicate names so without the check you'll upload 294 copies.
- **iCloud eviction**: If source files are in iCloud Drive, they show 0 blocks
  on disk. Copy them to a non-iCloud folder (~/Downloads/) first, which forces
  macOS to download the content. Then verify with this pattern before uploading:
  ```python
  def ensure_downloaded(fpath, timeout=60):
      """Force iCloud download and wait for blocks on disk."""
      with open(fpath, 'rb') as f:
          f.read(4096)  # trigger download
      for _ in range(timeout):
          if os.stat(fpath).st_blocks > 0:
              return True
          time.sleep(1)
      return False
  ```
  If `st_blocks` stays 0 after the timeout, skip the file — it's still an iCloud stub.
- **Resumable uploads**: `MediaFileUpload(resumable=True)` handles large PDFs
  (100MB+) that would time out on simple uploads.
- **MismatchingStateError on OAuth**: If anything hits the local OAuth server
  (`localhost:8899`) without OAuth query params — including opening `http://localhost:8899/`
  directly in a browser — the flow crashes with `MismatchingStateError: CSRF Warning!
  State not equal in request and response`. Always open the full Google OAuth URL, not
  localhost. If this error occurs, kill the process and restart with a fresh
  `run_local_server()` call.
