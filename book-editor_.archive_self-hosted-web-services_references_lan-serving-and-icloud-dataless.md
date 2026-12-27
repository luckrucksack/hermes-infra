# LAN-served static pages: verification + the iCloud "dataless" trap (2026-08-13)

Working recipe from serving a self-contained HTML quiz (Div Div's Daily Driver
Quiz) to a phone on the same Wi-Fi via `python3 -m http.server 8000`.

## The failure: "can't be reached" from other devices, but everything local works

Signature observed:

- Server up (`lsof -nP -i :8000` shows LISTEN), self-curl returns 200 on
  both `localhost` and the LAN IP.
- macOS firewall OFF (`socketfilterfw --getglobalstate` → disabled).
- Gateway pings; ARP table shows other devices on the LAN (`arp -a`).
- Server access log shows ZERO requests from foreign IPs.
- But `netstat -an | grep .8000 | grep ESTABLISHED` shows a phone DID open a
  TCP connection (e.g. `192.168.86.82.8000 192.168.86.224.52745 ESTABLISHED`).

When the connection opens but the page still fails, the network path is
FINE — the failure is server-side. Check the server's own log: the smoking
gun was a traceback inside http.server's `copyfile`:

```
File ".../shutil.py", line 256, in copyfileobj
    while buf := fsrc_read(length):
OSError: [Errno 11] Resource deadlock avoided
```

That is the READ of the source file failing (EAGAIN), not the socket.

## Root cause: iCloud Drive evicts Desktop files to "dataless" placeholders

- This user's `~/Desktop` is synced to iCloud Drive ("Desktop & Documents").
- iCloud evicts idle files: they become dataless placeholders. Reads return
  EAGAIN/errno 11 instead of data.
- Detection: `ls -lO <file>` shows flags `compressed,dataless`.
  `xattr -l <file>` shows `com.apple.provenance` (no fileprovider markers
  necessarily). Read test: `cat file > /dev/null` fails 20/20.
- My first curl succeeded because the file was freshly written and still
  materialized; eviction happened later. Serving from Desktop is a
  time bomb, not a stable config.

## Fix

1. NEVER serve from `~/Desktop` (or any iCloud-synced dir). Use a plain
   local dir: `~/Sites/<project>/`.
2. Don't `cp` the dataless file — reading it fails. REWRITE it (agent has the
   content; write_file fresh) or force materialization first
   (`brctl download <path>`).
3. Restart the server from the new dir:
   `cd ~/Sites/<project> && python3 -m http.server 8000`
4. Verify (below), then have the user retry from the device.

## Verification ladder (do all of these before declaring success)

```bash
# file is real, not a placeholder
ls -lO ~/Sites/<project>/<file>.html          # must NOT say dataless

# local reads are stable
FAIL=0; for i in $(seq 1 10); do cat f >/dev/null 2>&1 || FAIL=$((FAIL+1)); done; echo $FAIL

# full-content responses over BOTH localhost and LAN IP — compare byte count
# PITFALL: `wc -c` pads with spaces — strip or `"$N" != "29884"` false-fails.
BAD=0; for i in $(seq 1 10); do
  N=$(curl -s --max-time 5 http://192.168.86.82:8000/page.html | wc -c | tr -d ' ')
  [ "$N" != "29884" ] && { BAD=$((BAD+1)); echo "bad: $N"; }
done; echo "bad: $BAD/10"

# server log shows clean 200s, no tracebacks
# process(action=log) on the background server session
```

## End-to-end page QA without a human (browser_console click-through)

For an interactive page (quiz, form, wizard), drive the REAL DOM
programmatically and assert the full flow in one expression — faster and more
rigorous than screenshot-peeking:

```js
document.getElementById('startBtn').click();
var steps=[];
for(var r=0;r<10;r++){
  var opts=document.querySelectorAll('#options .option');
  opts[(r%2===0)?0:(opts.length-1)].click();          // mix right/wrong picks
  steps.push('q'+(r+1)+': feedback='+(!document.getElementById('feedback').classList.contains('hidden')));
  document.getElementById('nextBtn').click();
}
JSON.stringify({endVisible:!document.getElementById('endScreen').classList.contains('hidden'),
  score:document.getElementById('scoreNum').textContent,
  reviewItems:document.querySelectorAll('.review-item').length});
```

Assert: end screen visible, expected review count, then click the
"play again" path and confirm question 1 of 10 resets. Also run
`browser_console` (no expression) afterwards to confirm zero JS errors.

## Firewall / network notes (ruled out this session, check before blaming them)

- macOS firewall: `/usr/libexec/ApplicationFirewall/socketfilterfw
  --getglobalstate` (was off here).
- Interface identity: `networksetup -listallhardwareports` (en0 = Wi-Fi on
  the MacBook Air) + `ifconfig en0 | grep media`.
- LAN reachability evidence: `arp -a` shows resolved neighbors → no AP
  client-isolation on the main SSID; guest SSIDs ARE isolated by design.
- `netstat -an | grep ".8000" | grep ESTABLISHED` — watch for the remote
  device's connection; it separates "packets never arrive" from
  "connection opens but serve fails". This is the highest-value single probe.

## Wedged server: LISTENs but "Empty reply" (2026-09-08)

`python -m http.server` is single-threaded — one hung client connection
blocks every later request. Observed: a 10-day-old orphaned process (PPID 1,
`ps` state Ss) LISTENing on :8000, curl returning HTTP 000 / exit 52 "Empty
reply from server" on BOTH localhost and the Tailscale IP, no log activity.

Restart sequence:

1. `kill <pid>` ALONE in a foreground call, then confirm gone
   (`ps -p <pid>`). PITFALL: do NOT combine with the restart (`kill && nohup
   ... &`) — the nohup wrapper makes Hermes reject the whole command (exit
   -1), the kill never runs, and the restart then fails with "Address
   already in use" (Errno 48).
2. Start: `cd ~/Sites/<project> && python -m http.server 8000 --bind 0.0.0.0`
   via terminal `background=true` (long-lived server — no notify).
3. Verify: HTTP 200 on 127.0.0.1 AND the Tailscale IP (this Mac:
   100.116.128.73); `curl -s URL | shasum` vs `shasum <file>` to confirm the
   served content is current.

Ops-model note: the user has twice declined launchd for this server — it
stays a manually started background process; on wedge, just restart it.
