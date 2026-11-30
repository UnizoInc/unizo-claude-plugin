#!/usr/bin/env python3
"""Build the on-prem / air-gapped Unizo plugin ZIP.

SaaS customers don't need this: they connect the Unizo connector from the Claude directory.
On-prem customers get a ZIP of this plugin with their Unizo MCP server's URL and OAuth client ID
written into a bundled .mcp.json, and upload it as a plugin in their environment.

    python3 packaging/build_onprem_plugin.py \
        --url https://unizo.acme.internal/mcp \
        --client-id unizo-mcp-acme \
        [--callback-port 8765] [--scopes "openid profile"] [--customer acme] [--out dist/]

Standard library only. No secrets: the OAuth client is public (PKCE), so the ZIP holds no token or
client secret, and the script refuses one.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path
from urllib.parse import urlparse

REPO = Path(__file__).resolve().parent.parent
SERVER_NAME = "unizo"  # tools load as mcp__plugin_unizo_unizo__*; the skills expect this name

# What goes in the package: the plugin itself, nothing from development.
INCLUDE = [
    ".claude-plugin/plugin.json",
    ".claude-plugin/icon.png",
    "commands",
    "skills",
    "agents",
    "README.md",
]
SKIP_NAMES = {".DS_Store", "__pycache__", ".pytest_cache", ".ruff_cache"}


def fail(msg: str) -> None:
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(1)


def check_url(url: str) -> str:
    u = urlparse(url)
    local = u.hostname in ("localhost", "127.0.0.1")
    if u.scheme != "https" and not (u.scheme == "http" and local):
        fail(f"--url must start with https:// (http:// only for localhost): {url!r}")
    if not u.hostname:
        fail(f"--url has no host: {url!r}")
    if u.username or u.password or u.query or u.fragment:
        fail("--url must not carry credentials, a query string or a fragment")
    return url


def check_client_id(cid: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9._:\-]{1,200}", cid):
        fail(f"--client-id has unexpected characters: {cid!r}")
    return cid


def mcp_config(args: argparse.Namespace) -> dict:
    oauth: dict = {"clientId": args.client_id}
    if args.callback_port is not None:
        if not 1 <= args.callback_port <= 65535:
            fail("--callback-port must be 1-65535")
        oauth["callbackPort"] = args.callback_port
    if args.scopes:
        oauth["scopes"] = args.scopes
    return {"mcpServers": {SERVER_NAME: {"type": "http", "url": args.url, "oauth": oauth}}}


def files_to_pack() -> list[Path]:
    out: list[Path] = []
    for rel in INCLUDE:
        p = REPO / rel
        if not p.exists():
            fail(f"missing from the checkout: {rel}")
        if p.is_file():
            out.append(p)
            continue
        for f in sorted(p.rglob("*")):
            if f.is_file() and not (SKIP_NAMES & set(f.relative_to(REPO).parts)):
                out.append(f)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", required=True, help="the customer's Unizo MCP endpoint, e.g. https://unizo.acme.internal/mcp")
    ap.add_argument("--client-id", required=True, help="the OAuth client ID registered for Claude on that Unizo")
    ap.add_argument("--callback-port", type=int, help="fixed OAuth redirect port, if the client allows only one")
    ap.add_argument("--scopes", help="OAuth scopes, space-separated, if Unizo needs specific ones")
    ap.add_argument("--customer", help="label for the ZIP's filename (letters, digits, - _ .)")
    ap.add_argument("--out", default=str(REPO / "dist"), help="output folder (default: dist/)")
    args = ap.parse_args()

    check_url(args.url)
    check_client_id(args.client_id)
    if args.customer and not re.fullmatch(r"[A-Za-z0-9._\-]+", args.customer):
        fail("--customer may use only letters, digits, -, _ and .")

    manifest = json.loads((REPO / ".claude-plugin/plugin.json").read_text())
    version = manifest.get("version", "0.0.0")
    config = mcp_config(args)

    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    label = f"-{args.customer}" if args.customer else ""
    zip_path = out_dir / f"unizo-plugin-onprem{label}-{version}.zip"

    # Files sit at the ZIP's root (.claude-plugin/plugin.json at the top), as plugin upload expects.
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files_to_pack():
            z.write(f, f.relative_to(REPO).as_posix())
        z.writestr(".mcp.json", json.dumps(config, indent=2) + "\n")

    print(f"wrote {zip_path}")
    print(f"  plugin   unizo {version}")
    print(f"  server   {SERVER_NAME} -> {args.url}")
    print(f"  oauth    clientId={args.client_id}"
          + (f" callbackPort={args.callback_port}" if args.callback_port else "")
          + (f" scopes={args.scopes!r}" if args.scopes else ""))


if __name__ == "__main__":
    main()
