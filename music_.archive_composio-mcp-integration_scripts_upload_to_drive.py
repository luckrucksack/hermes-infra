#!/usr/bin/env python3
"""Upload PDFs from local batch folder to Google Drive with iCloud stub handling.

Usage:
  python upload_to_drive.py

Requires:
  - google-api-python-client, google-auth-oauthlib
  - ~/.hermes/google_client_secret.json (OAuth credentials)
  - BATCH_DIR and FOLDER_ID set below

First run opens browser for Google OAuth. Token is cached in pickle for reuse.
"""
import os, pickle, time
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = ['https://www.googleapis.com/auth/drive.file']
HOME = os.path.expanduser('~')
CRED_FILE = f'{HOME}/.hermes/google_client_secret.json'
TOKEN_FILE = f'{HOME}/.hermes/google_drive_token.pickle'
FOLDER_ID = 'SET_ME'            # Google Drive folder ID
BATCH_DIR = 'SET_ME'            # Local directory with PDFs to upload

def auth():
    """OAuth with token caching. Opens browser on first run."""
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
    flow = InstalledAppFlow.from_client_secrets_file(CRED_FILE, SCOPES)
    creds = flow.run_local_server(port=8899, open_browser=True, timeout_seconds=120)
    with open(TOKEN_FILE, 'wb') as f:
        pickle.dump(creds, f)
    return creds

def ensure_downloaded(fpath, timeout=60):
    """Force iCloud download by reading the file, wait for blocks on disk."""
    try:
        with open(fpath, 'rb') as f:
            f.read(4096)
        for _ in range(timeout):
            if os.stat(fpath).st_blocks > 0:
                return True
            time.sleep(1)
    except Exception:
        return False
    return os.stat(fpath).st_blocks > 0

def main():
    print("Auth...", flush=True)
    service = build('drive', 'v3', credentials=auth())
    print("Connected!\n", flush=True)

    pdfs = sorted([f for f in os.listdir(BATCH_DIR) if f.endswith('.pdf')])
    total = len(pdfs)
    print(f"Found {total} PDFs\n")

    uploaded = skipped = errors = 0
    for i, fname in enumerate(pdfs, 1):
        fpath = os.path.join(BATCH_DIR, fname)
        size_mb = os.path.getsize(fpath) / (1024*1024)

        # Skip if already in Drive
        q = f"name='{fname}' and '{FOLDER_ID}' in parents and trashed=false"
        if service.files().list(q=q, fields='files(id)').execute().get('files', []):
            print(f"[{i}/{total}] SKIP (in Drive): {fname}")
            os.remove(fpath)
            skipped += 1
            continue

        if not ensure_downloaded(fpath):
            print(f"[{i}/{total}] SKIP (iCloud stub): {fname}")
            skipped += 1
            continue

        try:
            media = MediaFileUpload(fpath, mimetype='application/pdf', resumable=True)
            service.files().create(
                body={'name': fname, 'parents': [FOLDER_ID]},
                media_body=media, fields='id'
            ).execute()
            print(f"[{i}/{total}] OK: {fname} ({size_mb:.1f}MB)")
            uploaded += 1
            os.remove(fpath)
        except Exception as e:
            print(f"[{i}/{total}] ERR: {fname}: {e}")
            errors += 1

    print(f"\nDone. Up:{uploaded} Skip:{skipped} Err:{errors}")

if __name__ == '__main__':
    main()
