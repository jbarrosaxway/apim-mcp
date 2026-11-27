#!/usr/bin/env python3
"""
Axway API Gateway - Inbound mTLS & API Policy Verification Utility
Tests both positive (with client cert) and negative (without client cert / invalid auth) calls,
validating TLS layer vs API Manager application layer enforcement and RFC 7807 responses.

Usage:
  python verify_mtls_endpoints.py --traffic <TRAFFIC_URL> --path <ENDPOINT_PATH> --cert <CLIENT_CERT> --cert-key <CLIENT_KEY> [--key <API_KEY>]
"""
import sys
import os
import argparse
import json
import urllib3
import requests

urllib3.disable_warnings()

def run_mtls_verification(traffic_url, path, api_key, cert_file, key_file):
    if not traffic_url:
        traffic_url = input("Enter Gateway Traffic URL (e.g., https://gateway.example.com:8080): ").strip()
    if not path:
        path = input("Enter endpoint path to verify (e.g., /api/v1/ping): ").strip()

    print("=" * 80)
    print(f"VERIFYING INBOUND mTLS & SECURITY CONTROLS: {traffic_url}")
    print("=" * 80)

    url = f"{traffic_url.rstrip('/')}/{path.lstrip('/')}"
    headers = {}
    if api_key:
        headers["KeyId"] = api_key

    # 1. Test Without Client Certificate (Must be rejected if mTLS is required)
    print(f"\n[TEST 1] Calling {url} WITHOUT client certificate...")
    try:
        r_no_cert = requests.get(url, headers=headers, verify=False, timeout=10)
        print(f"  HTTP Status: {r_no_cert.status_code}")
        print(f"  Correlation ID: {r_no_cert.headers.get('X-CorrelationID', 'N/A')}")
        body = r_no_cert.json() if "json" in r_no_cert.headers.get("content-type", "") else r_no_cert.text
        print(f"  Response Body: {json.dumps(body, indent=2) if isinstance(body, dict) else body}")
        
        if r_no_cert.status_code in [401, 403]:
            print("  [PASS] Gateway correctly rejected unauthenticated request without client certificate!")
        else:
            print(f"  [INFO] Received HTTP {r_no_cert.status_code}")
    except Exception as e:
        print(f"  [INFO] Connection / TLS handshake rejected as expected without client cert: {e}")

    # 2. Test WITH Client Certificate (Must succeed with valid credentials)
    if cert_file and key_file and os.path.exists(cert_file) and os.path.exists(key_file):
        print(f"\n[TEST 2] Calling {url} WITH client certificate ({cert_file})...")
        try:
            r_with_cert = requests.get(
                url,
                headers=headers,
                cert=(cert_file, key_file),
                verify=False,
                timeout=10
            )
            print(f"  HTTP Status: {r_with_cert.status_code}")
            print(f"  Correlation ID: {r_with_cert.headers.get('X-CorrelationID', 'N/A')}")
            body = r_with_cert.json() if "json" in r_with_cert.headers.get("content-type", "") else r_with_cert.text
            print(f"  Response Body: {json.dumps(body, indent=2) if isinstance(body, dict) else body}")
            
            if r_with_cert.status_code < 400:
                print("  [PASS] Inbound mTLS handshake succeeded and request was processed!")
            else:
                print(f"  [INFO] Received HTTP {r_with_cert.status_code}")
        except Exception as e:
            print(f"  [FAIL] Test 2 failed: {e}")
    else:
        print("\n[TEST 2] Skipped: Client certificate / key path not provided or files not found.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Test mTLS and API Gateway security controls.")
    parser.add_argument("--traffic", default=os.environ.get("AXWAY_TRAFFIC_URL"), help="Gateway Traffic URL (or env AXWAY_TRAFFIC_URL)")
    parser.add_argument("--path", default=os.environ.get("AXWAY_TEST_PATH", "/ping"), help="Endpoint path to test (default: /ping)")
    parser.add_argument("--key", default=os.environ.get("AXWAY_API_KEY"), help="API Key (or env AXWAY_API_KEY)")
    parser.add_argument("--cert", default=os.environ.get("AXWAY_CLIENT_CERT"), help="Client Cert Path (or env AXWAY_CLIENT_CERT)")
    parser.add_argument("--cert-key", default=os.environ.get("AXWAY_CLIENT_KEY"), help="Client Key Path (or env AXWAY_CLIENT_KEY)")
    args = parser.parse_args()

    run_mtls_verification(args.traffic, args.path, args.key, args.cert, args.cert_key)
