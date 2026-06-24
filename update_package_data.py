#!/usr/bin/env python3.12
"""Download npm malware vulnerabilities from osv.dev and build package_data.yaml.

The tool downloads every npm vulnerability published on osv.dev, keeps only the
malware advisories (files whose id starts with ``MAL-``), collects the affected
package versions as purls and writes them to a ``package_data.yaml`` file.
"""

from __future__ import annotations

import argparse
import io
import json
import urllib.request
import zipfile
from urllib.parse import quote

OSV_NPM_ALL_URL = "https://storage.googleapis.com/osv-vulnerabilities/npm/all.zip"


def npm_purl(name: str, version: str) -> str:
    """Build a purl for an npm package version.

    Scoped packages (e.g. ``@scope/pkg``) keep the scope as a namespace with the
    leading ``@`` percent-encoded, as required by the purl specification.
    """
    if name.startswith("@") and "/" in name:
        scope, _, pkg = name.partition("/")
        namespace = quote(scope, safe="")  # "@scope" -> "%40scope"
        return f"pkg:npm/{namespace}/{pkg}@{version}"
    return f"pkg:npm/{name}@{version}"


def collect_purls(zip_bytes: bytes) -> list[str]:
    """Extract sorted, de-duplicated malware purls from the osv zip archive."""
    purls: set[str] = set()
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as archive:
        for info in archive.infolist():
            filename = info.filename
            # Only malware advisories are relevant.
            if not filename.split("/")[-1].startswith("MAL-"):
                continue
            with archive.open(info) as handle:
                record = json.load(handle)
            for affected in record.get("affected", []):
                package = affected.get("package", {})
                name = package.get("name")
                if not name:
                    continue
                for version in affected.get("versions", []):
                    purls.add(npm_purl(name, version))
    return sorted(purls)


def write_package_data(purls: list[str], output_name: str) -> None:
    """Write the package_data.yaml file in the expected format."""
    lines = ["packages:"]
    for purl in purls:
        lines.append(f"  - {purl}:")
        lines.append("    - malware")
    with open(output_name, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build package_data.yaml from osv.dev npm malware advisories.",
    )
    parser.add_argument(
        "--output_name",
        required=True,
        help="Path where the package_data.yaml file will be created.",
    )
    args = parser.parse_args()

    print(f"Downloading {OSV_NPM_ALL_URL} ...")
    with urllib.request.urlopen(OSV_NPM_ALL_URL) as response:
        zip_bytes = response.read()

    print("Extracting malware purls ...")
    purls = collect_purls(zip_bytes)

    write_package_data(purls, args.output_name)
    print(f"Wrote {len(purls)} purls to {args.output_name}")


if __name__ == "__main__":
    main()
