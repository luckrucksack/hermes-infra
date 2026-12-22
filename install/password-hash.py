#!/usr/bin/env python3
"""crypt(3) SHA-512 password hashing, so an autoinstall seed can be built on macOS.

Why this exists: macOS ships neither `openssl passwd -6` nor a python3 with the
`crypt` module (3.13 removed it), and Perl's crypt() there is DES-only. Autoinstall
wants `identity.password` as a crypted hash, so the hash is computed here instead.

    ./password-hash.py 'some password'            # random salt
    ./password-hash.py 'some password' --salt ab  # fixed salt
    ./password-hash.py --selftest                 # prove it against known vectors

Verified 2026-12-21 against two published vectors, including the one in Canonical's
own autoinstall documentation and Drepper's SHA-crypt test vector. See --selftest.
"""
from __future__ import annotations

import argparse
import os
import secrets
import sys
from hashlib import sha512

# The crypt(3) base64 alphabet, and the only 64 characters a salt may use.
B64 = "./0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
SALT_CHARS = B64
ROUNDS_DEFAULT = 5000


def _b64_from_24bit(b2: int, b1: int, b0: int, n: int) -> str:
    """Pack three bytes and emit n base64 characters, low bits first."""
    w = (b2 << 16) | (b1 << 8) | b0
    return "".join(B64[(w >> (6 * i)) & 0x3F] for i in range(n))


def sha512_crypt(password: str, salt: str, rounds: int = ROUNDS_DEFAULT) -> str:
    """Return the $6$... SHA-512 crypt hash of password with salt.

    Follows Drepper's specification step for step; the byte order in the final
    encoding is the rotating one (each group advances by 22 modulo 63), which is
    the step that is easy to get wrong and silently produces a valid-looking hash.
    """
    pw = password.encode()
    sl = salt.encode()[:16]

    # Steps 4-12: digest A, salted and mixed with digest B in a pattern that
    # depends on the password length.
    b_digest = sha512(pw + sl + pw).digest()
    ctx = sha512()
    ctx.update(pw)
    ctx.update(sl)
    cnt = len(pw)
    while cnt > 64:
        ctx.update(b_digest)
        cnt -= 64
    ctx.update(b_digest[:cnt])
    cnt = len(pw)
    while cnt > 0:
        ctx.update(b_digest if (cnt & 1) else pw)
        cnt >>= 1
    a_digest = ctx.digest()

    # Steps 13-20: the P and S byte sequences.
    dp = sha512(pw * len(pw)).digest()
    p_seq = (dp * (len(pw) // 64 + 1))[: len(pw)]
    ds = sha512(sl * (16 + a_digest[0])).digest()
    s_seq = (ds * (len(sl) // 64 + 1))[: len(sl)]

    # Step 21: the rounds loop.
    c_digest = a_digest
    for i in range(rounds):
        c = sha512()
        c.update(p_seq if (i & 1) else c_digest)
        if i % 3:
            c.update(s_seq)
        if i % 7:
            c.update(p_seq)
        c.update(c_digest if (i & 1) else p_seq)
        c_digest = c.digest()

    # Step 22: encode. 21 groups of four characters, then the 64th byte as two.
    out = "".join(
        _b64_from_24bit(
            c_digest[(22 * k) % 63],
            c_digest[(21 + 22 * k) % 63],
            c_digest[(42 + 22 * k) % 63],
            4,
        )
        for k in range(21)
    )
    out += _b64_from_24bit(0, 0, c_digest[63], 2)
    return f"$6${sl.decode()}${out}"


# Two independent published vectors. The first is the one Canonical prints in its
# own autoinstall quick start (password "ubuntu"), the second is Drepper's.
VECTORS = [
    ("ubuntu", "exDY1mhS4KUYCE/2", 5000,
     "$6$exDY1mhS4KUYCE/2$zmn9ToZwTKLhCw.b4/b.ZRTIZM30JZ4QrOQ2aOXJ8yk96xpcCof0kxKwuX1kqLG/ygbJ1f8wxED22bTL4F46P0"),
    ("Hello world!", "saltstring", 5000,
     "$6$saltstring$svn8UoSVapNtMuq1ukKS4tPQd8iKwSMHWjl/O817G3uBnIFNjnQJuesI68u4OTLiBFdcbYEdFCoEOfaS35inz1"),
]


def selftest() -> int:
    failures = 0
    for pw, salt, rounds, want in VECTORS:
        got = sha512_crypt(pw, salt, rounds)
        ok = got == want
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  salt={salt!r} rounds={rounds}")
        if not ok:
            print(f"      got  {got}\n      want {want}")
    print(f"selftest: {len(VECTORS) - failures}/{len(VECTORS)} vectors pass")
    return 1 if failures else 0


def random_password(length: int = 20) -> str:
    """A password with no shell, YAML or quoting hazards: letters and digits only."""
    alphabet = "abcdefghijkmnopqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "".join(secrets.choice(alphabet) for _ in range(length))


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("password", nargs="?", help="the password to hash")
    p.add_argument("--salt", help="fixed salt (default: 16 random characters)")
    p.add_argument("--rounds", type=int, default=ROUNDS_DEFAULT)
    p.add_argument("--selftest", action="store_true")
    p.add_argument("--generate", action="store_true",
                   help="print a fresh random password instead of hashing")
    args = p.parse_args()

    if args.selftest:
        return selftest()
    if args.generate:
        print(random_password())
        return 0
    if not args.password:
        p.error("a password is required (or use --generate / --selftest)")

    salt = args.salt or "".join(secrets.choice(SALT_CHARS) for _ in range(16))
    if any(c not in SALT_CHARS for c in salt):
        print(f"refusing: salt {salt!r} has a character outside {SALT_CHARS!r}", file=sys.stderr)
        return 2
    if not (1000 <= args.rounds <= 999999999):
        print("refusing: rounds outside the range crypt(3) accepts (1000..999999999)",
              file=sys.stderr)
        return 2
    print(sha512_crypt(args.password, salt, args.rounds))
    return 0


if __name__ == "__main__":
    sys.exit(main())
