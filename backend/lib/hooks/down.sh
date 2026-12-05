#!/bin/bash
# down.sh: OpenVPN --down hook. Runs when the tunnel goes down.
#
# A disconnect you asked for leaves a marker file; `batovpn disconnect` sends
# its own popup then. Without the marker this is a drop, so we warn.
# DNS is restored either way. The kill switch is never touched here.

BATOVPN_LIB="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=../load.sh
. "$BATOVPN_LIB/load.sh"

dns_restore
rm -f "$CONNECTED_AT_FILE"

if [ -f "$DISCONNECT_MARKER" ]; then
  exit 0
fi

if setting_on killswitch; then
  notify "VPN dropped · internet blocked"
else
  notify "VPN dropped · normal internet"
fi
exit 0
