#!/bin/bash
# get.sh: download a BatoVPN release and run its install.sh. Run it on Batocera:
#
#   curl -fsSL https://raw.githubusercontent.com/ArchontisKostis/batovpn/main/scripts/get.sh | bash
#
# Installs or updates to the latest release. Arguments go to install.sh:
#   ... | bash -s -- --uninstall
# Pin a release with BATOVPN_VERSION:
#   ... | BATOVPN_VERSION=0.1.0 bash

set -euo pipefail

REPO=ArchontisKostis/batovpn

version="${BATOVPN_VERSION:-}"
if [ -z "$version" ]; then
  # /releases/latest redirects to /releases/tag/v<version>
  latest="$(curl -fsSLI -o /dev/null -w '%{url_effective}' "https://github.com/$REPO/releases/latest")"
  version="${latest##*/v}"
fi
case $version in
  "" | *[!0-9.]*) echo "Could not find a BatoVPN release (got: $version)" >&2; exit 1 ;;
esac

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

url="https://github.com/$REPO/releases/download/v$version/batovpn-$version.zip"
echo "Downloading BatoVPN $version"
curl -fsSL "$url" -o "$tmp/batovpn.zip"
# ponytail: python3 is always on Batocera (the app needs it), unzip may not be.
# It drops exec bits; install.sh sets them again.
python3 -m zipfile -e "$tmp/batovpn.zip" "$tmp"
bash "$tmp/system/batovpn/install.sh" "$@"
