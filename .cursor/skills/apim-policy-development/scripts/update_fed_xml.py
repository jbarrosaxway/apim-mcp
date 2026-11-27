#!/usr/bin/env python3
"""
Axway API Gateway - Direct FED XML Modification Utility
Directly inspects and updates XML entities inside an Axway FED (ZIP archive)
and recalculates the corresponding SHA256 checksums.

Why this exists:
  When Axway's projpack CLI fails due to missing environment variables (${env.PORT.*}),
  this utility allows surgical updates directly on the Federated Entity Store archive.

Usage:
  python update_fed_xml.py --fed current-target-env.fed --out target-updated.fed --pk -5018252883319304591 --replacement new_entity.xml
"""
import sys
import os
import zipfile
import hashlib
import argparse

def update_entity_in_fed(source_fed, target_fed, entity_pk, new_entity_xml):
    if not os.path.exists(source_fed):
        raise FileNotFoundError(f"Source FED '{source_fed}' does not exist.")

    with zipfile.ZipFile(source_fed, "r") as z_in:
        primary_name = None
        sha_name = None
        for n in z_in.namelist():
            if "PrimaryStore" in n and n.endswith(".xml"):
                primary_name = n
            elif "PrimaryStore" in n and n.endswith(".sha256"):
                sha_name = n

        if not primary_name:
            raise ValueError("PrimaryStore XML file not found inside FED archive.")

        print(f"[*] Found PrimaryStore in FED: {primary_name}")
        primary_xml = z_in.read(primary_name).decode("utf-8")

        needle = f'entityPK="{entity_pk}"'
        if needle not in primary_xml:
            raise ValueError(f"Entity with PK '{entity_pk}' not found in PrimaryStore XML.")

        start_tag = primary_xml.rfind("<entity ", 0, primary_xml.find(needle))
        end_tag = primary_xml.find("</entity>", start_tag) + len("</entity>")
        old_entity_str = primary_xml[start_tag:end_tag]

        print(f"[*] Replacing entity PK {entity_pk} ({len(old_entity_str)} chars)...")
        updated_primary = primary_xml[:start_tag] + new_entity_xml.strip() + primary_xml[end_tag:]
        new_sha256 = hashlib.sha256(updated_primary.encode("utf-8")).hexdigest()
        print(f"[*] Recalculated SHA256: {new_sha256}")

        with zipfile.ZipFile(target_fed, "w", compression=zipfile.ZIP_DEFLATED) as z_out:
            for item in z_in.infolist():
                if item.filename == primary_name:
                    z_out.writestr(item, updated_primary.encode("utf-8"))
                    print(f"  [✔] Wrote updated {item.filename}")
                elif item.filename == sha_name:
                    z_out.writestr(item, new_sha256.encode("utf-8"))
                    print(f"  [✔] Wrote updated {item.filename}")
                else:
                    z_out.writestr(item, z_in.read(item.filename))

    print(f"[SUCCESS] Created updated FED: {target_fed} ({os.path.getsize(target_fed)} bytes)")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Update entity inside Axway FED archive.")
    parser.add_argument("--fed", required=True, help="Input FED file path")
    parser.add_argument("--out", required=True, help="Output FED file path")
    parser.add_argument("--pk", required=True, help="EntityPK to replace")
    parser.add_argument("--replacement", required=True, help="File containing new XML entity snippet")
    args = parser.parse_args()

    with open(args.replacement, "r", encoding="utf-8") as f:
        replacement_xml = f.read()

    update_entity_in_fed(args.fed, args.out, args.pk, replacement_xml)
