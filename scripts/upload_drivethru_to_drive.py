#!/usr/bin/env python3
"""Upload PDFs from DriveThruRPG to Google Drive with OAuth flow."""
import os, sys, pickle, json
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = ['https://www.googleapis.com/auth/drive.file']
CREDENTIALS_FILE = os.path.expanduser('~/.hermes/google_client_secret.json')
TOKEN_FILE = os.path.expanduser('~/.hermes/google_drive_token.pickle')
DRIVE_FOLDER_ID = '1XWHUCROX2ooX_ftNlE9LDT24uOs0F1eb'  # DriveThruRPG folder
SOURCE_DIR = os.path.expanduser('~/Documents/DriveThruRPG')

def get_drive_service():
    creds = None
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, 'rb') as token:
            creds = pickle.load(token)
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
            creds = flow.run_local_server(port=8899, open_browser=False)
            print(f"\n>>> VISIT THIS URL: {flow.authorization_url()}")
            print(f">>> Or visit: http://localhost:8899")
        
        with open(TOKEN_FILE, 'wb') as token:
            pickle.dump(creds, token)
    
    return build('drive', 'v3', credentials=creds)

def upload_file(service, filepath, folder_id):
    filename = os.path.basename(filepath)
    
    # Check if already exists in Drive folder
    query = f"name='{filename}' and '{folder_id}' in parents and trashed=false"
    results = service.files().list(q=query, fields='files(id)').execute()
    existing = results.get('files', [])
    if existing:
        return f"SKIP (exists): {filename}"
    
    media = MediaFileUpload(filepath, mimetype='application/pdf', resumable=True)
    file_metadata = {
        'name': filename,
        'parents': [folder_id],
    }
    
    file = service.files().create(body=file_metadata, media_body=media, fields='id').execute()
    return f"OK: {filename} → {file.get('id')}"

def main():
    print("Connecting to Google Drive...")
    service = get_drive_service()
    print("Connected.")
    
    # Walk all PDFs
    uploaded = 0
    skipped = 0
    errors = 0
    
    for root, dirs, files in os.walk(SOURCE_DIR):
        for f in sorted(files):
            if not f.endswith('.pdf'):
                continue
            filepath = os.path.join(root, f)
            size_mb = os.path.getsize(filepath) / (1024 * 1024)
            
            if size_mb < 0.1:  # Skip evicted files (0 bytes on disk)
                print(f"EVICTED (skip): {f} — needs iCloud download first")
                skipped += 1
                continue
            
            try:
                result = upload_file(service, filepath, DRIVE_FOLDER_ID)
                print(f"[{uploaded+skipped+errors+1}] {result}")
                if result.startswith('OK'):
                    uploaded += 1
                elif 'SKIP' in result:
                    skipped += 1
            except Exception as e:
                print(f"ERROR: {f}: {e}")
                errors += 1
    
    print(f"\nDone. Uploaded: {uploaded}, Skipped: {skipped}, Errors: {errors}")

if __name__ == '__main__':
    main()
