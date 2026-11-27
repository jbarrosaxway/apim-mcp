#!/usr/bin/env python3
"""
Axway API Gateway - Node Manager Trace Retrieval Utility
Queries internal execution traces from Axway Admin Node Manager (ANM) by Correlation ID.

Usage:
  python fetch_gateway_trace.py <Correlation-ID> --anm <ANM_URL> [--user <USER>] [--password <PASSWORD>]
"""
import sys
import os
import argparse
import getpass
import urllib3
import requests

urllib3.disable_warnings()

def fetch_trace(cid, anm_host, username, password, instance_name="instance-1"):
    if not anm_host:
        anm_host = input("Enter Admin Node Manager URL (e.g., https://anm.example.com:8090): ").strip()
    if not username:
        username = input("ANM Username (default: admin): ").strip() or "admin"
    if not password:
        password = getpass.getpass("ANM Password: ").strip()

    clean_cid = cid.replace("Id-", "").split()[0]
    url = f"{anm_host.rstrip('/')}/api/router/service/{instance_name}/ops/trace/{clean_cid}"
    print(f"[*] Querying trace from: {url}")

    r = requests.get(url, auth=(username, password), verify=False, timeout=10)
    if r.status_code != 200:
        print(f"[ERROR] Failed to query trace: HTTP {r.status_code} - {r.text[:300]}")
        return []

    items = r.json()
    print(f"\n{'='*75}\nTRACE LOG FOR CORRELATION ID: {cid}\n{'='*75}")
    for it in items:
        if isinstance(it, dict):
            t = it.get("time", "")
            lvl = it.get("level", "")
            txt = it.get("text", it.get("message", ""))
            print(f"[{t}] [{lvl}] {txt}")
        else:
            print(it)
    print(f"{'='*75}\nTotal log entries: {len(items)}\n")
    return items

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fetch Axway trace logs by Correlation ID.")
    parser.add_argument("cid", help="Correlation ID (e.g. Id-7b73bc6afe3446a47ae9012b or without Id-)")
    parser.add_argument("--anm", default=os.environ.get("AXWAY_ANM_HOST"), help="ANM Host URL (or env AXWAY_ANM_HOST)")
    parser.add_argument("--user", default=os.environ.get("AXWAY_ANM_USER"), help="ANM Admin Username (or env AXWAY_ANM_USER)")
    parser.add_argument("--password", default=os.environ.get("AXWAY_ANM_PASSWORD"), help="ANM Admin Password (or env AXWAY_ANM_PASSWORD)")
    parser.add_argument("--instance", default=os.environ.get("AXWAY_INSTANCE_NAME", "instance-1"), help="Gateway instance name (default: instance-1)")
    args = parser.parse_args()

    fetch_trace(args.cid, args.anm, args.user, args.password, args.instance)
