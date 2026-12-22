#!/usr/bin/env python3
"""Configure a running AdGuard Home for Hermina, over its REST API.

Why a script and not just the YAML: AdGuardHome.yaml is the shipped artifact, and this is
how a setting gets changed on a live box without hand-editing a file a restart is about to
read. It is also how that YAML was generated in the first place, against a throwaway
instance on the Mac, so the shipped template is what a real AdGuard Home writes rather than
something typed by hand.

Two things this script knows that cost time to learn:

* The API's field names are NOT the YAML's. It is `dnssec_enabled` here and `enable_dnssec`
  there (read from AdGuard Home v1.0.3's own openapi/openapi.yaml). Go's JSON decoder
  ignores a field it does not know without complaining, so a wrong name is a silent no-op.
  Hence: GET the current object, change only the keys we mean, POST the whole thing back,
  and print the HTTP status of every call.
* The mesh is a DNS proxy, so the whole house is one client as far as this server is
  concerned, which is why the rate limit is raised from the default 20/s: that default
  would be one bucket for every device in the house.

Usage: configure-agh.py [http://host:port] [user] [password]
"""
import base64
import json
import sys
import urllib.error
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:3000"
USER = sys.argv[2] if len(sys.argv) > 2 else "chris"
PW = sys.argv[3] if len(sys.argv) > 3 else ""
AUTH = base64.b64encode(f"{USER}:{PW}".encode()).decode()

MESH_IP = "192.168.86.1"          # the mesh proxies every LAN query, so it is the only client
PRO = "https://raw.githubusercontent.com/hagezi/dns-blocklists/main/adblock/pro.txt"
TIF = "https://raw.githubusercontent.com/hagezi/dns-blocklists/main/adblock/tif.txt"


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + "/control" + path, data=data, method=method,
                                 headers={"Authorization": "Basic " + AUTH,
                                          "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            raw = r.read().decode()
            try:
                return r.status, json.loads(raw)
            except json.JSONDecodeError:
                return r.status, raw
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:400]


def step(label, method, path, body=None):
    code, resp = call(method, path, body)
    # Idempotence: re-running must not fail on work already done.
    if code == 400 and isinstance(resp, str) and ("already exists" in resp or "same name" in resp):
        code = 200
    print(f"[{'ok  ' if code == 200 else 'FAIL'}] {label}: HTTP {code}"
          + ("" if code == 200 else f" -> {resp}"))
    return code, resp


# --- DNS: the resolver chain and the cache -----------------------------------------
_, dns = call("GET", "/dns_info")
dns.update({
    # Unbound on loopback is the only upstream. `[/lan/]` sends local names back to the
    # mesh, which is the only thing that knows them.
    "upstream_dns": ["127.0.0.1:5335", f"[/lan/]{MESH_IP}"],
    "upstream_mode": "load_balance",
    "bootstrap_dns": ["9.9.9.9", "149.112.112.112"],
    # Fallback is consulted only when unbound itself is unreachable. A house with no DNS at
    # all is worse than one whose queries go to Quad9 while the resolver is down.
    "fallback_dns": ["9.9.9.9", "149.112.112.112"],
    # 200/s per /24, not the default 20: the mesh is ONE client to this server, so the
    # default bucket throttles the whole household together and starts answering REFUSED.
    "ratelimit": 200,
    "ratelimit_subnet_len_ipv4": 24,
    "ratelimit_subnet_len_ipv6": 56,
    "refuse_any": True,
    "cache_enabled": True,
    "cache_size": 4194304,
    "cache_ttl_min": 60,
    "cache_optimistic": True,
    # Unbound validates DNSSEC. Two validators that can disagree turn working lookups into
    # SERVFAIL for no gain, so this stays off.
    "dnssec_enabled": False,
    "edns_cs_enabled": False,
    "disable_ipv6": False,
    "protection_enabled": True,
    "resolve_clients": True,
    "blocking_mode": "default",
    "blocked_response_ttl": 10,
    "upstream_timeout": 10,
    "use_private_ptr_resolvers": True,
})
step("dns_config", "POST", "/dns_config", dns)

# --- Filtering: one curated list pair, not a stack of overlapping ones ---------------
step("filtering enabled", "POST", "/filtering/config",
     {"enabled": True, "interval": 24, "filters_update_interval": 24})
for url in ("https://adguardteam.github.io/HostlistsRegistry/assets/filter_1.txt",
            "https://adguardteam.github.io/HostlistsRegistry/assets/filter_2.txt"):
    step(f"drop default list {url.rsplit('/', 1)[-1]}", "POST", "/filtering/remove_url", {"url": url})
for name, url in [("HaGeZi Multi PRO (ads, trackers, telemetry)", PRO),
                  ("HaGeZi Threat Intelligence Feeds (malware, phishing)", TIF)]:
    step(f"blocklist: {name}", "POST", "/filtering/add_url",
         {"name": name, "url": url, "whitelist": False})

# --- The mesh gets a name in the log ------------------------------------------------
step("name the mesh as a client", "POST", "/clients/add",
     {"name": "Google Nest Wifi mesh (the LAN's own resolver)", "ids": [MESH_IP],
      "use_global_settings": True, "ignore_querylog": False, "ignore_statistics": False})

# --- Retention ----------------------------------------------------------------------
# The API's `interval` is milliseconds (GET returns 604800000 for the 7d in the YAML), so
# this is 7 days. Sending seconds gets "unsupported interval: less than an hour".
_, ql = call("GET", "/querylog/config")
if isinstance(ql, dict):
    ql["interval"] = 604800000        # 7 days, in milliseconds
    ql["enabled"] = True
    step("query log 7 days", "PUT", "/querylog/config/update", ql)
_, st = call("GET", "/stats/config")
if isinstance(st, dict):
    st["interval"] = 604800000
    step("statistics 7 days", "PUT", "/stats/config/update", st)

print("\n--- as stored ---")
_, d = call("GET", "/dns_info")
print(json.dumps({k: d[k] for k in ("upstream_dns", "bootstrap_dns", "fallback_dns", "ratelimit",
                                    "dnssec_enabled", "cache_size", "protection_enabled")}, indent=2))
_, f = call("GET", "/filtering/status")
print("filters:", json.dumps(f.get("filters"), indent=2))
print("clients:", json.dumps(call("GET", "/clients")[1].get("clients"), indent=2))
