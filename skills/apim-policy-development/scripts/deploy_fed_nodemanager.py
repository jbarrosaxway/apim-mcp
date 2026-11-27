#!/usr/bin/env python
"""
Axway API Gateway - Node Manager FED Deployment Utility
Executes via Axway Jython runtime:
  cmd.exe /c "C:\\Axway-7.7.20260228\\apigateway\\Win32\\bin\\jython.bat" deploy_fed_nodemanager.py <fed_file> [group_name]

Requirements:
  - Must run with Axway's embedded Jython (has access to com.vordel.* and nmdeployment libraries).
"""
import sys
import os

def deploy():
    fed_path = sys.argv[1] if len(sys.argv) > 1 else None
    if not fed_path:
        print("Usage: jython deploy_fed_nodemanager.py <fed_path> [group_name]")
        fed_path = raw_input("Enter path to .fed archive: ").strip()

    group_name = sys.argv[2] if len(sys.argv) > 2 else "QuickStart Group"
    
    nm_url = os.environ.get("AXWAY_NM_URL")
    if not nm_url:
        nm_url = raw_input("Enter Node Manager Deployment API URL (e.g., https://anm.example.com:8090/api): ").strip()

    nm_user = os.environ.get("AXWAY_NM_USER", "admin")
    nm_pass = os.environ.get("AXWAY_NM_PASSWORD")
    if not nm_pass:
        import getpass
        nm_pass = getpass.getpass("Node Manager Password: ").strip()

    full_fed_path = os.path.abspath(fed_path)
    if not os.path.exists(full_fed_path):
        print("[ERROR] FED file does not exist: %s" % full_fed_path)
        sys.exit(1)

    print("[*] Target FED file: %s (%d bytes)" % (full_fed_path, os.path.getsize(full_fed_path)))
    print("[*] Connecting to NodeManagerDeployAPI at %s..." % nm_url)

    from nmdeployment import NodeManagerDeployAPI
    try:
        api = NodeManagerDeployAPI.create(nm_url, nm_user, nm_pass)
        print("[*] Deploying %s to group '%s'..." % (full_fed_path, group_name))
        results = api.deployFileToGroup(group_name, full_fed_path)
        print("[SUCCESS] Deployment triggered successfully! Gateway results:")
        for gw, res in results.items():
            print("  -> Gateway: %s => %s" % (str(gw), str(res)))
    except Exception, e:
        print("[ERROR] Deployment failed: %s" % str(e))
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    deploy()
