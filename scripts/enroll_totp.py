"""Create a Google Authenticator secret and QR code for the admin console.

    python -m scripts.enroll_totp            # new secret
    python -m scripts.enroll_totp --secret X # re-show the QR for an existing secret

Scan the QR with Google Authenticator, then set ADMIN_TOTP_SECRET in your host's
environment variables. The secret is never written to the repository.
"""
from __future__ import annotations

import argparse
import os
import sys

import qrcode

from core.totp import new_secret, provisioning_uri, qr_png


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--secret", help="existing base32 secret to re-display")
    ap.add_argument("--account", default=os.getenv("ADMIN_TOTP_ACCOUNT", "admin"))
    ap.add_argument("--issuer", default=os.getenv("ADMIN_TOTP_ISSUER", "Prakash AI Portfolio"))
    ap.add_argument("--png", help="also write the QR code to this PNG file (keep it out of git)")
    args = ap.parse_args()

    secret = (args.secret or new_secret()).replace(" ", "").upper()
    uri = provisioning_uri(secret, args.account, args.issuer)

    qr = qrcode.QRCode(border=1)
    qr.add_data(uri)
    qr.print_ascii(invert=True)
    if args.png:
        with open(args.png, "wb") as fh:
            fh.write(qr_png(uri))
        print(f"QR code written to {args.png}")
    print("\nScan the QR code above with Google Authenticator, then set:\n")
    print(f"  ADMIN_TOTP_SECRET={secret}\n")
    print("Keep this secret private. Anyone with it can generate admin codes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
