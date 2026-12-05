#!/bin/bash
# up.sh: OpenVPN --route-up hook. Runs when the tunnel and its routes are up.
# Sets the tunnel's DNS, records the connect time and sends a popup.

BATOVPN_LIB="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=../load.sh
. "$BATOVPN_LIB/load.sh"

provider_load

dns_choice=$(provider_dns)
if [ "$dns_choice" = "pushed" ]; then
  mapfile -t servers < <(dns_pushed)
else
  read -r -a servers <<<"$dns_choice"
fi
dns_set "${servers[@]}"

date +%s >"$CONNECTED_AT_FILE"
rm -f "$DISCONNECT_MARKER"

label=$(server_meta "$(server_current)" | sed -n 's/.*"label":"\([^"]*\)".*/\1/p')
notify "VPN connected${label:+ · $label}"
exit 0
