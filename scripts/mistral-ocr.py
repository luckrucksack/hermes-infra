#!/usr/bin/env python3
"""mistral-ocr — free OCR via the Mistral API key, local fallback.

  mistral-ocr.py <file.pdf|png|jpg> [--out out.md] [--force-local]

Primary: mistral-ocr-latest on the MISTRAL_API_KEY (in ~/.hermes/.env).
The API call goes through curl (the system Python's CA store is too thin to
verify api.mistral.ai). Fallback (API failure or --force-local): local
pymupdf text extraction via the tools python. Both failing exits 1 with the
reason — never silent.
"""
import argparse
import base64
import glob
import json
import os
import subprocess
import sys

API = "https://api.mistral.ai/v1/ocr"
MODEL = "mistral-ocr-latest"

TOOLS_PY = None
unusable = []
for p in sorted(glob.glob(os.path.expanduser("~/.hermes/tools/python-*/bin/python3")),
                reverse=True):
    try:
        subprocess.run([p, "-c", "import pymupdf"], capture_output=True, timeout=20)
        TOOLS_PY = p
        break
    except Exception as exc:
        unusable.append("%s (%s)" % (p, type(exc).__name__))
        continue
if TOOLS_PY is None and unusable:
    print("mistral-ocr: no tools python could import pymupdf; tried " + ", ".join(unusable),
          file=sys.stderr)


def api_key():
    p = os.path.expanduser("~/.hermes/.env")
    if os.path.isfile(p):
        for ln in open(p):
            if ln.startswith("MISTRAL_API_KEY="):
                return ln.split("=", 1)[1].strip().strip('"')
    return os.environ.get("MISTRAL_API_KEY", "")


def ocr_api(path):
    mime = {".pdf": "application/pdf", ".png": "image/png",
            ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}.get(
        os.path.splitext(path)[1].lower(), "application/octet-stream")
    data = base64.b64encode(open(path, "rb").read()).decode()
    body = ('{"model":"%s","document":{"type":"document_url","document_url":'
            '"data:%s;base64,%s"}}' % (MODEL, mime, data))
    r = subprocess.run(
        ["curl", "-s", "-m", "90", API,
         "-H", "Authorization: Bearer %s" % api_key(),
         "-H", "Content-Type: application/json", "-d", body],
        capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("curl exit %d" % r.returncode)
    try:
        pages = json.loads(r.stdout).get("pages", [])
    except Exception:
        raise RuntimeError("non-JSON response: %s" % r.stdout[:120])
    md = "\n\n".join(pg.get("markdown", "") for pg in pages)
    if not md.strip():
        raise RuntimeError("empty markdown")
    return md


def ocr_local(path):
    if not TOOLS_PY:
        raise RuntimeError("no tools python with pymupdf")
    one = ("import pymupdf,sys;d=pymupdf.open(sys.argv[1]);"
           "print('\\n'.join(p.get_text() for p in d))")
    r = subprocess.run([TOOLS_PY, "-c", one, path],
                       capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise RuntimeError("pymupdf exit %d: %s" % (r.returncode, r.stderr[:120]))
    if not r.stdout.strip():
        raise RuntimeError("pymupdf returned no text (scanned-image pages?)")
    return r.stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--out")
    ap.add_argument("--force-local", action="store_true")
    a = ap.parse_args()
    if not os.path.isfile(a.file):
        print("error: no such file: %s" % a.file, file=sys.stderr)
        return 2
    engine = None
    if not a.force_local:
        try:
            md = ocr_api(a.file)
            engine = "mistral-ocr"
        except Exception as e:
            print("[mistral-ocr] API failed (%s: %s) — local fallback"
                  % (type(e).__name__, e), file=sys.stderr)
    if engine is None:
        try:
            md = ocr_local(a.file)
            engine = "pymupdf"
        except Exception as e:
            print("[mistral-ocr] FAILED: API down and local engine failed "
                  "(%s: %s)" % (type(e).__name__, e), file=sys.stderr)
            return 1
    out = a.out or "-"
    if out == "-":
        print(md)
    else:
        open(out, "w").write(md)
    print("[mistral-ocr] OK via %s -> %s" % (engine, out), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
