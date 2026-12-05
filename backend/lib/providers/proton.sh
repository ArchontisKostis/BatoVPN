# shellcheck shell=bash
# proton.sh: Proton VPN. Overrides only what differs from generic.sh.
#
# Server files: Proton dashboard → Downloads → OpenVPN configuration files,
# platform GNU/Linux, UDP. Login: Account → "OpenVPN / IKEv2 username"
# (not the Proton account password).

# shellcheck source=/dev/null
. "$PROVIDERS_DIR/generic.sh"

provider_info() {
  echo '{"id":"proton","label":"Proton VPN","description":"Proton DNS, login from your Proton account","needs_login":true}'
}

# Proton always needs the login line, even if a file omits it.
provider_prepare() {
  generic_prepare "$1" "$2" 1
}

# Proton's DNS, only reachable inside the tunnel.
provider_dns() {
  echo "10.2.0.1"
}

# gr-99.protonvpn.udp.ovpn → {"cc":"GR","label":"Greece · gr-99"}
provider_server_meta() {
  local file=$1 base id cc country host
  base=$(basename "$file")
  id=${base%%.*}
  cc=$(printf '%s' "${id%%-*}" | tr '[:lower:]' '[:upper:]')
  country=$(proton_country "$cc")
  host=$(awk '$1 == "remote" {print $2; exit}' "$file" | tr -d '\r')
  printf '{"cc":%s,"city":"","label":%s,"host":%s}\n' \
    "$(json_str "$cc")" "$(json_str "${country:+$country · }$id")" "$(json_str "$host")"
}

provider_explain() {
  case $1 in
    *AUTH_FAILED*) echo "Wrong OpenVPN username or password. Use the OpenVPN / IKEv2 login from your Proton account, not your account password." ;;
    *) generic_explain "$1" ;;
  esac
}

proton_country() {
  case $1 in
    AT) echo Austria ;; BE) echo Belgium ;; BG) echo Bulgaria ;; CA) echo Canada ;;
    CH) echo Switzerland ;; CY) echo Cyprus ;; CZ) echo Czechia ;; DE) echo Germany ;;
    DK) echo Denmark ;; ES) echo Spain ;; FI) echo Finland ;; FR) echo France ;;
    GR) echo Greece ;; HU) echo Hungary ;; IE) echo Ireland ;; IT) echo Italy ;;
    JP) echo Japan ;; NL) echo Netherlands ;; NO) echo Norway ;; PL) echo Poland ;;
    PT) echo Portugal ;; RO) echo Romania ;; SE) echo Sweden ;; TR) echo Turkey ;;
    UK|GB) echo "United Kingdom" ;; US) echo "United States" ;;
  esac
}
