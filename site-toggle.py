#!/usr/bin/env python3
"""Point hostnames at a staging (offline screen) or live Cloudflare Worker.

Usage:
    python3 site-toggle.py staging          # dry-run: print the plan
    python3 site-toggle.py staging --apply  # execute the plan
    python3 site-toggle.py live --apply

Configuration comes only from the environment — nothing account-specific
is hardcoded:

    CLOUDFLARE_API_TOKEN   API token with Workers Routes edit on the zone
    CLOUDFLARE_ZONE_ID     zone that owns the hostnames
    CLOUDFLARE_ACCOUNT_ID  account that owns the Workers (optional; read
                           for operator context, routes are zone-scoped)
    MATRIX_HOSTNAMES       comma-separated, e.g. "example.com,www.example.com"
    MATRIX_STAGING_SCRIPT  Worker script name for staging (default: website-staging)
    MATRIX_LIVE_SCRIPT     Worker script name for live    (default: website)

Safety: dry-run is the default. Only routes whose pattern exactly matches
"<hostname>/*" for a configured hostname are deleted/recreated; every
other route in the zone is left untouched. The token is sent only in the
Authorization header and is never printed.
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.request

API_BASE = "https://api.cloudflare.com/client/v4"


def env(name, default=None, required=False):
    value = os.environ.get(name, default)
    if required and not value:
        sys.exit(f"error: {name} is not set (see .env.example)")
    return value


def api(method, path, token, body=None):
    """One Cloudflare API call. Returns (status, parsed_json)."""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        API_BASE + path,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        try:
            return exc.code, json.loads(exc.read().decode())
        except Exception:
            return exc.code, {}


def plan(mode, hostnames, staging_script, live_script):
    """Pure plan builder (unit-tested): target script + route patterns."""
    target = {"staging": staging_script, "live": live_script}[mode]
    patterns = [f"{host.strip()}/*" for host in hostnames if host.strip()]
    if not patterns:
        sys.exit("error: MATRIX_HOSTNAMES has no hostnames")
    return target, patterns


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("mode", choices=["staging", "live"])
    parser.add_argument("--apply", action="store_true",
                        help="execute (default is a dry-run that only prints)")
    args = parser.parse_args(argv)

    token = env("CLOUDFLARE_API_TOKEN", required=True)
    zone = env("CLOUDFLARE_ZONE_ID", required=True)
    env("CLOUDFLARE_ACCOUNT_ID")  # optional operator context; not sent
    hostnames = env("MATRIX_HOSTNAMES", required=True).split(",")
    target, patterns = plan(
        args.mode,
        hostnames,
        env("MATRIX_STAGING_SCRIPT", "website-staging"),
        env("MATRIX_LIVE_SCRIPT", "website"),
    )

    status, body = api("GET", f"/zones/{zone}/workers/routes", token)
    if status != 200 or not body.get("success"):
        sys.exit(f"error: listing routes failed (HTTP {status})")
    existing = [r for r in body.get("result", []) if r.get("pattern") in patterns]

    verb = "would" if not args.apply else "will"
    for route in existing:
        print(f"{verb} delete route {route['pattern']} (script: {route.get('script')})")
    for pattern in patterns:
        print(f"{verb} add route {pattern} -> {target}")
    if not args.apply:
        print("dry-run only — re-run with --apply to execute")
        return 0

    for route in existing:
        status, _ = api("DELETE", f"/zones/{zone}/workers/routes/{route['id']}", token, {})
        print(f"delete {route['pattern']}: HTTP {status}")
        if status not in (200, 404):
            sys.exit(f"error: delete failed for {route['pattern']} (HTTP {status})")
    for pattern in patterns:
        status, _ = api("POST", f"/zones/{zone}/workers/routes", token,
                        {"pattern": pattern, "script": target})
        print(f"add {pattern} -> {target}: HTTP {status}")
        if status != 200:
            sys.exit(f"error: add failed for {pattern} (HTTP {status})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
