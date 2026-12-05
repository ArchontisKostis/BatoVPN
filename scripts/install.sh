#!/bin/bash
# install.sh: install, update or remove BatoVPN over SSH.
#
# Not needed when you unzip the release into the share; use it when you work
# from a terminal on Batocera.
#
#   bash install.sh                 install or update from this checkout/zip
#   bash install.sh --uninstall     remove BatoVPN, keep settings and servers
#   bash install.sh --purge         remove BatoVPN and its settings and servers
#   --prefix DIR                    install somewhere other than /userdata (tests)
#   --no-enable                     don't enable the boot service

set -euo pipefail

PREFIX=/userdata
MODE=install
ENABLE=1
while [ $# -gt 0 ]; do
  case $1 in
    --prefix) PREFIX=$2; shift ;;
    --uninstall) MODE=uninstall ;;
    --purge) MODE=purge ;;
    --no-enable) ENABLE=0 ;;
    -h | --help) sed -n '2,13p' "$0"; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
  shift
done

HOME_DIR="$PREFIX/system/batovpn"
SERVICE="$PREFIX/system/services/batovpn"
PORT="$PREFIX/roms/ports/BatoVPN.sh"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Works from a repo checkout (scripts/install.sh) or from an installed copy
# inside system/batovpn (install.sh next to bin/, lib/, app/, common/).
if [ -d "$HERE/../backend" ]; then
  SRC_BIN="$HERE/../backend/bin"; SRC_LIB="$HERE/../backend/lib"; SRC_APP="$HERE/../app"
  SRC_COMMON="$HERE/../common"
  SRC_VERSION="$HERE/../VERSION"; SRC_SERVICE="$HERE/../integration/services/batovpn"
  SRC_PORT="$HERE/../integration/ports/BatoVPN.sh"
else
  SRC_BIN="$HERE/bin"; SRC_LIB="$HERE/lib"; SRC_APP="$HERE/app"; SRC_COMMON="$HERE/common"
  SRC_VERSION="$HERE/VERSION"
  SRC_SERVICE="$HERE/../services/batovpn"; SRC_PORT="$HERE/../../roms/ports/BatoVPN.sh"
fi

cli() {
  BATOVPN_HOME="$HOME_DIR" BATOVPN_USERDATA="$PREFIX" bash "$HOME_DIR/bin/batovpn" "$@"
}

uninstall() {
  if [ -f "$HOME_DIR/bin/batovpn" ]; then
    cli disconnect >/dev/null 2>&1 || true
    cli killswitch off >/dev/null 2>&1 || true
  fi
  command -v batocera-services >/dev/null 2>&1 && batocera-services disable batovpn >/dev/null 2>&1 || true
  rm -f "$SERVICE" "$PORT"
  rm -rf "${HOME_DIR:?}/bin" "${HOME_DIR:?}/lib" "${HOME_DIR:?}/app" "${HOME_DIR:?}/common" "${HOME_DIR:?}/VERSION" \
    "${HOME_DIR:?}/install.sh"
  if [ "$MODE" = purge ]; then
    rm -rf "$HOME_DIR"
    echo "BatoVPN removed, including settings, logins and server files."
  else
    echo "BatoVPN removed. Settings, logins and server files kept in $HOME_DIR."
  fi
}

install() {
  mkdir -p "$HOME_DIR" "$(dirname "$SERVICE")" "$(dirname "$PORT")"
  if [ "$(readlink -f "$SRC_BIN")" != "$(readlink -f "${HOME_DIR:?}/bin")" ]; then
    rm -rf "${HOME_DIR:?}/bin" "${HOME_DIR:?}/lib" "${HOME_DIR:?}/app" "${HOME_DIR:?}/common"
    cp -r "$SRC_BIN" "$SRC_LIB" "$HOME_DIR/"
    cp -r "$SRC_APP" "${HOME_DIR:?}/app"
    cp -r "$SRC_COMMON" "${HOME_DIR:?}/common"
    cp "$SRC_VERSION" "${HOME_DIR:?}/VERSION"
  fi
  [ -f "$SRC_SERVICE" ] && cp "$SRC_SERVICE" "$SERVICE"
  [ -f "$SRC_PORT" ] && cp "$SRC_PORT" "$PORT"
  find "$HOME_DIR" -name '__pycache__' -type d -prune -exec rm -rf {} +
  chmod +x "$HOME_DIR/bin/batovpn" "$SERVICE" "$PORT" 2>/dev/null || true
  mkdir -p "$HOME_DIR/servers/proton" "$HOME_DIR/servers/generic" "$HOME_DIR/config/providers/proton" "$HOME_DIR/logs"

  cli migrate
  if [ "$ENABLE" = 1 ] && command -v batocera-services >/dev/null 2>&1; then
    batocera-services enable batovpn >/dev/null 2>&1 || true
  fi
  echo "BatoVPN $(cat "${HOME_DIR:?}/VERSION") installed in $HOME_DIR"
  cli doctor || true
  echo
  echo "Next: Main menu > Game settings > Update gamelists, then open Ports > BatoVPN."
}

if [ "$MODE" = install ]; then install; else uninstall; fi
