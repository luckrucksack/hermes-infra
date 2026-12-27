# Google OAuth Consent Screen Debugging

Complete troubleshooting flow for Google OAuth consent failures when setting up
Hermes Google Workspace integration.

## Error: org_internal — "This client is restricted to users within its organization"

**Meaning:** The OAuth app is set to "Internal" user type — only Workspace org members
can use it.

**Fix in Google Cloud Console (via cua-driver or manual):**

1. Navigate to Audience page: `open -a Safari "https://console.cloud.google.com/auth/audience"`
2. User type shows "Internal" → click **"Make external"** button
3. Modal appears: "Make external?" with two radio options:
   - **Testing** (default) — only test users can access. Select this.
   - In production — public access, requires app verification
4. Click **Confirm**
5. Page reloads showing "External" with "Make internal" button
6. Scroll down to "Test users" section → click **"+ Add users"**
7. Slide-out panel opens → type email in text field
8. **CRITICAL:** Press `return` to commit the email as a chip. Counter changes from "0/100" to "1/100"
9. Click **Save**
10. Verify table shows the email with a trash icon

**Propagation delay:** Google OAuth consent changes can take 1-5 minutes to propagate.
If you still get org_internal after making changes, wait 60s and retry.

## Unverified App Warning (Safari)

After fixing user type, the OAuth flow shows:
`accounts.google.com/signin/oauth/warning`

This is the **unverified app interstitial**. Safari renders it as a warning box.
The "Continue" button appears but clicking it does nothing — the page is stuck.

**Fix:** User must click **"Advanced"** (small link at bottom-left of warning),
then **"Go to Hermes agent (unsafe)"**. After that, the real consent screen loads.

**AppleScript cannot click these links** — the DOM elements aren't exposed to
System Events. The user must manually click through.

**Alternative:** Use Chrome instead of Safari. Chrome handles the unverified app
warning more reliably and the Continue button works without the Advanced dance.
`open -a "Google Chrome" "<auth_url>"`

## Local HTTP Server for Redirect Capture

Instead of relying on `localhost:1` (which shows an error page and requires the
user to copy the URL), start a local server to catch the redirect automatically:

```bash
# Start server on a high port
python3 -c "
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)
        code = params.get('code', [None])[0]
        error = params.get('error', [None])[0]
        if code:
            with open('/tmp/oauth_code.txt', 'w') as f:
                f.write(code)
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            self.wfile.write(b'<h1>Done!</h1><p>Close this tab.</p>')
            import threading
            threading.Thread(target=self.server.shutdown).start()
        elif error:
            print(f'Auth error: {error}', flush=True)
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'<h1>Access denied</h1><p>Try again.</p>')
        else:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'Waiting...')

s = HTTPServer(('0.0.0.0', 8899), Handler)
print('Listening on port 8899', flush=True)
s.serve_forever()
" &

# Then generate auth URL with matching redirect_uri
# REDIRECT_URI = "http://localhost:8899"
```

This catches both `code=` (success) and `error=access_denied` (user clicked Cancel).

## Auth URL Redirect Port

The `google-workspace` skill's setup.py uses `http://localhost:1` as redirect URI.
Google's OAuth for "installed" (Desktop) app types allows any localhost port,
even if the client secret only lists `http://localhost` (port 80). The port
mismatch is NOT a problem.

## Scope Sensitivity

Requesting sensitive scopes (Gmail modify, Drive full access) triggers stricter
verification. For initial setup, use a single narrow scope:

```python
SCOPES = ["https://www.googleapis.com/auth/drive"]  # just Drive
```

Add more scopes later — the token can be refreshed with broader consent.
