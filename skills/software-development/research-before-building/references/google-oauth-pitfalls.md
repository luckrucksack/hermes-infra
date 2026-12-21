# Google OAuth Pitfalls

Two recurring failure modes when setting up Google OAuth for Hermes skills.

## 1. `org_internal` — "This client is restricted to users within its organization"

**Symptom:** After opening the OAuth URL in the browser, Google shows an error:
```
This client is restricted to users within its organization.
```
or the redirect URL contains `authError=CgxvcmdfaW50ZXJuYWw...` (base64-encoded "org_internal").

**Root cause:** The OAuth consent screen's **User Type** is set to "Internal" — only users in the same Google Workspace organization can authorize the app. Non-Workspace Gmail accounts (`@gmail.com`) are locked out.

**Fix (Google Cloud Console — current UI as of Jul 2026):**

The OAuth consent screen settings live under the **Google Auth Platform** interface (not the old "APIs & Services").

1. Go to https://console.cloud.google.com/auth/audience
2. In the sidebar: **Audience** → find **User type** section
3. If it says "Internal," click the **"Make external"** button (not "Edit")
4. In the modal, select **"Testing"** (not "In production") — keeps the app available only to test users
5. Click **Confirm**
6. Scroll down to **Test users** → click **"+ Add users"**
7. In the slide-out panel: click the text field → type the email → **press Return** to commit the entry (counter should increment from "0/100" to "1/100") → click **Save**
8. **Wait 2-5 minutes** for the change to propagate across Google's systems
9. Retry the OAuth flow

After clicking "Make external" → "Confirm," the `org_internal` error may still appear for several minutes. Google's infrastructure caches the old setting. Don't assume the change didn't take — just wait and retry.

**Automating the UI:** If driving this via `computer_use`:
- Use `set_value` (not `type`) for AXTextField in the "Add users" panel — `type` via CGEvent may not register in React forms
- After typing the email, press `return` to commit it as a chip/badge before clicking "Save" — Google's form requires this Enter-to-commit step
- If `AXPress` on the Save button returns -25202, fall back to `click(coordinate=[...])` using the element's bounds center
- Use `grep` + regex on the SOM file (piped to `python3 -c`) to find element indices — faster than parsing the full JSON

**Detection:** You can read Safari's URL to check for the error without the user telling you:
```bash
osascript -e 'tell application "Safari" to get URL of front document'
```
If the URL contains `authError=` or the page title is "Error 403," the consent screen needs fixing.

## 2. Automated browsers blocked — "This browser or app may not be secure"

**Symptom:** `browser_navigate` + `browser_type` on Google's sign-in page triggers:
```
Couldn't sign you in
This browser or app may not be secure.
```

**Root cause:** Google's sign-in page detects headless/automated browsers and blocks them. The Browserbase/headless Chrome fingerprint triggers this.

**Fix:** Never use `browser_navigate` / `browser_type` for Google OAuth flows. Instead:
```bash
open -a Safari "https://accounts.google.com/o/oauth2/auth?..."
```
This opens the URL in the user's real Safari, which passes Google's security checks.

After the user completes the flow, capture the redirect code with:
```bash
osascript -e 'tell application "Safari" to get URL of front document'
```
The URL will contain `?code=4/0A...&scope=...` in the address bar when the redirect completes (the page itself will show a connection error since `localhost:1` isn't reachable — that's expected).

## 4. Unverified app warning — consent screen appears stuck

**Symptom:** After resolving `org_internal`, the consent screen loads but clicking "Continue" does nothing. The page doesn't redirect. The URL shows `signin/oauth/warning` rather than `consentsummary`. The user says "it's stuck."

**Root cause:** Google shows an **unverified app** interstitial warning because the app is in Testing mode and hasn't been verified. The "Continue" button on this warning page is a non-functional overlay — the actual flow requires clicking through a hidden path.

**Fix:** Tell the user:
1. Look for **"Advanced"** at the bottom-left of the warning box (small text link)
2. Click **"Advanced"**
3. Click **"Go to Hermes agent (unsafe)"**
4. This reveals the real consent screen where Continue works

**Detection:** Check Safari's URL:
```bash
osascript -e 'tell application "Safari" to get URL of front document'
```
If it contains `signin/oauth/warning`, the user is on the interstitial.

**Prevention:** Using only non-sensitive scopes (just `drive` instead of `drive` + `gmail.send` + `gmail.modify`) reduces the chance of triggering this warning. The warning is scope-dependent — Google flags apps requesting sensitive/restricted scopes.

## 5. Skill doc flag mismatch

**Symptom:** with flags from the SKILL.md fails with "unrecognized arguments."

**Example:** The `google-workspace` skill documents:
```bash
$GSETUP --auth-url --services email,calendar --format json
```
But the actual `setup.py` only supports: `--check`, `--check-live`, `--client-secret`, `--auth-url`, `--auth-code`, `--revoke`, `--install-deps`.

**Fix:** Always run `--help` on the actual script before following skill docs verbatim. The `--services` flag doesn't exist — the script uses whatever scopes are configured in the client secret. `--auth-url` prints the URL directly to stdout (not JSON).
