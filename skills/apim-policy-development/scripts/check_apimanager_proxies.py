#!/usr/bin/env python3
"""
Axway API Manager - Proxy & Security Policy Inspection Utility
Queries published API proxies from Axway API Manager REST API (/api/portal/v1.3/proxies)
and reports inbound security devices (e.g. two-way SSL, API Key, PassThrough) and
outbound routing profiles.

Usage:
  python check_apimanager_proxies.py --portal <PORTAL_URL> [--user <USER>] [--pass <PASSWORD>]
"""
import sys
import os
import json
import argparse
import getpass
import urllib3
import requests

urllib3.disable_warnings()

def check_proxies(portal_url, user, password, filter_name=None):
    if not portal_url:
        portal_url = input("Enter API Manager Portal URL (e.g., https://apimanager.example.com:8075): ").strip()
    if not user:
        user = input("API Manager Username (default: apiadmin): ").strip() or "apiadmin"
    if not password:
        password = getpass.getpass("API Manager Password: ").strip()

    api_url = f"{portal_url.rstrip('/')}/api/portal/v1.3/proxies"
    print(f"[*] Querying API Manager proxies from {api_url}...")

    s = requests.Session()
    s.auth = (user, password)
    s.verify = False

    r = s.get(api_url, timeout=15)
    if r.status_code != 200:
        print(f"[ERROR] Failed to fetch proxies: HTTP {r.status_code} - {r.text[:300]}")
        sys.exit(1)

    proxies = r.json()
    print(f"[✔] Retrieved {len(proxies)} proxies from API Manager.\n")

    for p in proxies:
        name = p.get("name", "Unnamed")
        path = p.get("path", "")
        state = p.get("state", "unknown")
        
        if filter_name and filter_name.lower() not in name.lower() and filter_name.lower() not in path.lower():
            continue

        print(f"============================================================")
        print(f"API: {name}")
        print(f"  Path:       {path}")
        print(f"  State:      {state}")
        print(f"  Version:    {p.get('version')}")
        
        # Security profiles
        sec_profiles = p.get("securityProfiles", [])
        for sp in sec_profiles:
            devices = [d.get("type") for d in sp.get("devices", [])]
            print(f"  Inbound Security Profile '{sp.get('name')}': devices = {devices}")
            
        # Authentication profiles
        auth_profiles = p.get("authenticationProfiles", [])
        for ap in auth_profiles:
            print(f"  Auth Device '{ap.get('name')}': type = {ap.get('type')}")

        # Outbound profiles
        out_profiles = p.get("outboundProfiles", {})
        for k, op in out_profiles.items():
            route_policy = op.get("routePolicy")
            fault_policy = op.get("faultHandlerPolicy")
            print(f"  Outbound Profile '{k}':")
            print(f"    Route Type:          {op.get('routeType')}")
            print(f"    Routing Policy:      {route_policy}")
            print(f"    Fault Handler Policy:{fault_policy}")
            print(f"    Auth Profile:        {op.get('authenticationProfile')}")
    print("============================================================\n")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Inspect API Manager published proxies.")
    parser.add_argument("--portal", default=os.environ.get("AXWAY_PORTAL_URL"), help="Portal URL (or env AXWAY_PORTAL_URL)")
    parser.add_argument("--user", default=os.environ.get("AXWAY_PORTAL_USER"), help="Portal Admin Username (or env AXWAY_PORTAL_USER)")
    parser.add_argument("--pass", dest="password", default=os.environ.get("AXWAY_PORTAL_PASSWORD"), help="Portal Admin Password (or env AXWAY_PORTAL_PASSWORD)")
    parser.add_argument("--filter", default=None, help="Filter by API name or path substring")
    args = parser.parse_args()

    check_proxies(args.portal, args.user, args.password, args.filter)
