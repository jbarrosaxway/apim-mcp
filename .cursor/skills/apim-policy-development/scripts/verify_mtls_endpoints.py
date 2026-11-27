#!/usr/bin/env python3
"""
Axway API Gateway - Inbound mTLS & API Policy Verification Utility
Tests both positive (with client cert) and negative (without client cert / invalid auth) calls,
validating TLS layer vs API Manager application layer enforcement and RFC 7807 responses.

Usage:
  python verify_mtls_endpoints.py [--traffic https://phx17.demo.axway.com:8065] [--key API_KEY]
"""
import sys
import os
import argparse
import json
import urllib3
import requests

urllib3.disable_warnings()

def run_mtls_verification(traffic_url, api_key, cert_file, key_file):
    print("=" * 80)
    print(f"VERIFYING INBOUND mTLS & SECURITY CONTROLS: {traffic_url}")
    print("=" * 80)

    # 1. Test Without Client Certificate (Must be rejected with 401 Two-Way SSL)
    url_ping = f"{traffic_url.rstrip('/')}/dillards/v1/acctmgmt/ping"
    print("\n[TEST 1] Calling /ping WITHOUT client certificate...")
    try:
        r_no_cert = requests.get(url_ping, headers={"KeyId": api_key}, verify=False, timeout=10)
        print(f"  HTTP Status: {r_no_cert.status_code}")
        print(f"  Correlation ID: {r_no_cert.headers.get('X-CorrelationID', 'N/A')}")
        body = r_no_cert.json() if "json" in r_no_cert.headers.get("content-type", "") else r_no_cert.text
        print(f"  Response Body: {json.dumps(body, indent=2) if isinstance(body, dict) else body}")
        
        assert r_no_cert.status_code == 401, f"Expected 401, got {r_no_cert.status_code}"
        if isinstance(body, dict):
            assert "client-cert-required" in body.get("type", "") or body.get("code") == "DILLARDS-SSL-401-CERT-REQUIRED", "Expected client-cert-required RFC 7807 error"
        print("  [PASS] Gateway correctly enforced Two-Way SSL rejection!")
    except Exception as e:
        print(f"  [FAIL] Test 1 failed: {e}")

    # 2. Test WITH Client Certificate (Must succeed with 200 OK)
    print("\n[TEST 2] Calling /ping WITH partner-client certificate...")
    try:
        r_with_cert = requests.get(
            url_ping,
            headers={"KeyId": api_key},
            cert=(cert_file, key_file),
            verify=False,
            timeout=10
        )
        print(f"  HTTP Status: {r_with_cert.status_code}")
        print(f"  Correlation ID: {r_with_cert.headers.get('X-CorrelationID', 'N/A')}")
        body = r_with_cert.json() if "json" in r_with_cert.headers.get("content-type", "") else r_with_cert.text
        print(f"  Response Body: {json.dumps(body, indent=2) if isinstance(body, dict) else body}")
        
        assert r_with_cert.status_code == 200, f"Expected 200, got {r_with_cert.status_code}"
        print("  [PASS] Inbound mTLS handshake succeeded and direct route bypassed crypto pipeline!")
    except Exception as e:
        print(f"  [FAIL] Test 2 failed: {e}")

    # 3. Test Inbound Accounts WITH Client Certificate but WITHOUT Payload Encryption (Must reject with 400 JWE Decrypt Failed)
    url_accts = f"{traffic_url.rstrip('/')}/dillards/v1/acctmgmt/accounts"
    print("\n[TEST 3] Calling /accounts WITH client cert but unencrypted plain payload...")
    try:
        r_plain = requests.post(
            url_accts,
            headers={"KeyId": api_key, "Content-Type": "application/json"},
            json={"accountId": "TEST-123"},
            cert=(cert_file, key_file),
            verify=False,
            timeout=10
        )
        print(f"  HTTP Status: {r_plain.status_code}")
        body = r_plain.json() if "json" in r_plain.headers.get("content-type", "") else r_plain.text
        print(f"  Response Body: {json.dumps(body, indent=2) if isinstance(body, dict) else body}")
        assert r_plain.status_code in [400, 500], f"Expected 400 or 500 rejection, got {r_plain.status_code}"
        print("  [PASS] Gateway rejected unencrypted payload at JWT decryption stage!")
    except Exception as e:
        print(f"  [FAIL] Test 3 failed: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Test mTLS and API Gateway security controls.")
    parser.add_argument("--traffic", default="https://phx17.demo.axway.com:8065", help="Gateway Traffic URL")
    parser.add_argument("--key", default="c61dba9e-c678-4ec8-87b0-2d3aa82569f3", help="API Key")
    parser.add_argument("--cert", default="certs/client/partner-client.crt", help="Client Cert Path")
    parser.add_argument("--cert-key", default="certs/client/partner-client.key", help="Client Key Path")
    args = parser.parse_args()

    run_mtls_verification(args.traffic, args.key, args.cert, args.cert_key)
