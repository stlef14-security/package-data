#!/usr/bin/env bash
#
# Step 2: compare the freshly generated package_data.yaml against the one in the
# latest GitHub release. If the sha256 matches, there is nothing to do. If it
# differs (or no previous release exists), publish a new release with the new
# file attached.
#
# Requires the `gh` CLI authenticated via GH_TOKEN / GITHUB_TOKEN.

set -euo pipefail

NEW_FILE="${1:-package_data.yaml}"
ASSET_NAME="package_data.yaml"

if [[ ! -f "${NEW_FILE}" ]]; then
  echo "error: new file '${NEW_FILE}' not found" >&2
  exit 1
fi

sha256() {
  # Portable sha256: prefer sha256sum, fall back to shasum (macOS).
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1" | awk '{print $1}'
  else
    shasum -a 256 "$1" | awk '{print $1}'
  fi
}

new_sha="$(sha256 "${NEW_FILE}")"
echo "New file sha256:     ${new_sha}"

workdir="$(mktemp -d)"
trap 'rm -rf "${workdir}"' EXIT

old_sha=""
if gh release download --pattern "${ASSET_NAME}" --dir "${workdir}" 2>/dev/null; then
  old_sha="$(sha256 "${workdir}/${ASSET_NAME}")"
  echo "Latest release sha256: ${old_sha}"
else
  echo "No previous release asset found; treating as changed."
fi

if [[ "${new_sha}" == "${old_sha}" ]]; then
  echo "No changes detected. Stopping."
  exit 0
fi

tag="data-$(date -u +%Y%m%d-%H%M%S)"
echo "Changes detected. Creating release ${tag} ..."
gh release create "${tag}" "${NEW_FILE}" \
  --title "${tag}" \
  --notes "Automated package_data.yaml update (sha256: ${new_sha})."

echo "Release ${tag} created."
