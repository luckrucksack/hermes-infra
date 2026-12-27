# Composio OAuth Consent Fix for Google

When Google OAuth returns `org_internal` ("This client is restricted to users within its organization"), the OAuth app is set to Internal. Fix in Google Cloud Console:

## Change from Internal to External

1. Go to https://console.cloud.google.com/auth/audience
2. Click **"Make external"** button
3. In the modal, select **"Testing"** (not "In production")
4. Click **Confirm**
5. Wait ~60 seconds for Google to propagate the change

## Add Test User

1. On the same Audience page, scroll to **"Test users"** section
2. Click **"+ Add users"**
3. Type the email (e.g., `luckyrucksack@gmail.com`) and press **Enter** (critical — the React form requires Enter to register the entry before Save)
4. Counter should increment to "1 / 100"
5. Click **Save**

## Fixing Stuck Consent Screen ("Continue" Does Nothing)

When the consent page appears but clicking Continue doesn't redirect:

**Root cause:** The redirect URI points to `http://localhost:1` or another port where nothing is listening. Browsers silently block the redirect.

**Fix:** Start a Python HTTP server BEFORE opening the auth URL:

```python
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        params = parse_qs(urlparse(self.path).query)
        code = params.get('code', [None])[0]
        if code:
            with open('/tmp/oauth_code.txt', 'w') as f:
                f.write(code)
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'Done! Close this tab.')
            import threading
            threading.Thread(target=self.server.shutdown).start()
        else:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'Waiting...')

HTTPServer(('0.0.0.0', 8899), Handler).serve_forever()
```

Then generate auth URL with `http://localhost:8899` as redirect URI.

## Unverified App Warning

When the consent flow shows `signin/oauth/warning` instead of the consent screen:

1. Click **"Advanced"** (bottom left of the warning box)
2. Click **"Go to [app name] (unsafe)"**
3. Normal consent screen loads

## Pitfalls

- Google Cloud Console changes take 1-5 minutes to propagate. If OAuth still returns `org_internal` after saving, wait and retry.
- Safari sometimes blocks the OAuth redirect to `localhost:N` ports. Using a port with a live HTTP server (rather than `localhost:1`) catches the code automatically.
- The `google-workspace` skill's SKILL.md lists `--services` and `--format json` flags on `setup.py` but these don't exist. The actual flags are: `--check`, `--check-live`, `--client-secret PATH`, `--auth-url`, `--auth-code CODE`, `--revoke`, `--install-deps`. Always run `--help` before following skill documentation.
- **New Google Cloud Console UI (2026)**: The old "APIs & Services → OAuth consent screen" path now redirects to "Google Auth Platform". User Type (Internal/External) is under the **Audience** tab.
- Sensitive scopes (Gmail modify/send + Drive full access) trigger extra warning screens. Use minimal scopes (just `drive`) for the initial auth, then expand later.
