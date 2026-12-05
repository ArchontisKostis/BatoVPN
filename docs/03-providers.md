# 03 · Providers

![Provider picker](images/Choose_provider.png)

## Why

Running OpenVPN, the kill switch and the UI are the same for every VPN. Only five things differ between services, so those five things become an interface, and each VPN service is one file that implements it. This is the Strategy pattern, done as plugin files.

## What differs between providers

| Concern | Proton VPN | Generic (any `.ovpn`) |
|---|---|---|
| Preparing the file | Strip `up`/`down` lines (Batocera has no `update-resolv-conf`); point `auth-user-pass` at our login file | Strip `up`/`down`; add login path only if the file asks for one |
| Login | OpenVPN/IKEv2 username + password from the Proton account (not the account password) | Optional; some files use certificates only |
| DNS in the tunnel | Fixed: `10.2.0.1` | Whatever the server pushes (read by our own `up` hook) |
| Server info | From the filename: `gr-99.protonvpn.udp.ovpn` → GR, gr-99 | From the `remote` host in the file |
| Error hints | `AUTH_FAILED` → "use the OpenVPN/IKEv2 login from your Proton account" | Generic wording |

## The contract

Every provider file defines these five functions:

```bash
provider_info                 # JSON: {"id":"proton","label":"Proton VPN","needs_login":true}
provider_prepare SRC DST      # write a cleaned, runnable copy of SRC to DST
provider_dns                  # print DNS server(s), or "pushed" to use the server's own
provider_server_meta FILE     # JSON: {"cc":"GR","city":"Athens","label":"gr-99"}
provider_explain LOG_LINE     # print a plain-language message, or nothing
```

### Generic first, override the rest

`generic.sh` implements all five with sensible defaults, so it alone supports any `.ovpn`. A real provider loads it first and overrides only what's different:

```bash
# lib/providers/proton.sh
. "$BATOVPN_LIB/providers/generic.sh"

provider_info() { echo '{"id":"proton","label":"Proton VPN","needs_login":true}'; }
provider_dns()  { echo "10.2.0.1"; }

provider_server_meta() {   # gr-99.protonvpn.udp.ovpn → GR / gr-99
  local base; base=$(basename "$1"); local id=${base%%.*}
  printf '{"cc":"%s","label":"%s"}\n' "$(echo "${id%%-*}" | tr a-z A-Z)" "$id"
}

provider_explain() {
  case "$1" in
    *AUTH_FAILED*) echo "Wrong OpenVPN username or password. Use the OpenVPN / IKEv2 login from your Proton account." ;;
    *) generic_explain "$1" ;;
  esac
}
```

## The loader

`lib/vpn/provider.sh` is the only file that knows providers exist as files:

1. Reads `provider=` from `config/settings.conf` (default `generic`).
2. Loads `lib/providers/<id>.sh`.
3. Checks all five functions are defined; otherwise falls back to `generic` and records the error for the Logs screen.
4. Exposes them to core scripts.

Core scripts call `provider_dns`, `provider_prepare` and so on, and never check which provider is active.

## Files per provider

```
system/batovpn/
├── lib/providers/<id>.sh            the plugin
├── servers/<id>/*.ovpn              its server files
└── config/providers/<id>/auth.txt   its login (only if needed)
```

Logins never mix between providers, and each provider remembers its last server in `settings.conf` (`server.<id>=…`).

## Adding a provider

1. Copy `generic.sh` to `<id>.sh` and override what differs.
2. Create `servers/<id>/` and drop the `.ovpn` files in.
3. Add `config/providers/<id>/auth.txt` if the service needs a login.
4. Run `batovpn doctor`, which checks the contract and test-prepares every server file.
5. Open the Provider screen and it's listed.

No change to the app, the CLI or the core.

## What is deliberately not abstracted

**WireGuard** is a different *tunnel program*, not a different provider. If it's ever needed, it becomes a second, separate interface (`tunnel_up` / `tunnel_down`) next to this one. Keeping the two axes separate means adding it later won't disturb providers.
