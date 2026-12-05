# 10 · Mobile app: architecture

The phone app is **a second remote control for the same system**. It does not add a second VPN, a second set of settings or a second source of truth. Everything it shows comes from the `batovpn` command on Batocera, exactly like the TV app.

Screens: the **Mobile app** page of the design canvas. API reference: [11 · Remote API](11-remote-api.md). Phone code layout: [12 · Mobile client](12-mobile-client.md).

## What gets added

| Part | Where | Job | Size |
|---|---|---|---|
| **Remote API** (`remote/`) | Batocera | Answers the phone on the home network and turns each request into one `batovpn` call | Python stdlib, ~500 lines |
| **Pairing** (`remote/pairing.py`, `batovpn remote …`) | Batocera | Codes on the TV, one token per phone, unpairing | ~150 lines |
| **Phones screen** (`app/screens/phones.py`) | TV app | Turn phone control on, show the pairing code, list and unpair phones | One screen |
| **Mobile app** (`mobile/`) | Phone | The 12 screens on the canvas | React Native + Expo |
| **Contract** (`docs/api/remote-v1.yaml`) | Repo | One description of the API; phone types are generated from it, server responses are tested against it | One file |

Nothing in `lib/` (tunnel, kill switch, DNS, providers) changes. The CLI gets a few small additions (below).

## Layers

```
 TV                                   Phone (same Wi-Fi)
 Controller                           Touch
   │                                    │
 BatoVPN TV app (pygame)              BatoVPN mobile (React Native)
   │                                    │  HTTP + token, LAN only
   │                                  Remote API  (remote/, port 8645)
   │                                    │
   └──────────── common/backend.py ─────┘   ← one Python wrapper, used by both
                       │
                 batovpn CLI   ← still the only door into the system (D-06)
                       │
        core lib  ·  provider plugins  ·  openvpn · iptables · DNS
```

The TV app and the Remote API use **the same `Backend` class** (`RealBackend` calls the CLI, `FakeBackend` invents data). That is why the class moves from `app/backend.py` to `common/backend.py`. One consequence matters a lot for development: `python3 -m remote --fake` runs a fake Batocera on the PC, and the phone talks to it on the Wi-Fi with no Batocera involved.

## How the parts start

No new Batocera service and no new shim. The existing boot service already runs `batovpn start`; that command starts the Remote API too when `remote=on` in `settings.conf`.

| Action | What happens |
|---|---|
| Boot | `batovpn start` → kill switch → autoconnect → if `remote=on`: start `python3 -m remote` in the background (pid in `/tmp/batovpn/remote.pid`) |
| Turn on **Phone control** (TV app or `batovpn remote on`) | `remote=on` saved, API started now |
| Turn it off | `remote=off` saved, API stopped, paired phones are kept |
| `batovpn stop` | API stopped with the VPN |

Phone control is **off by default** (D-21). Until you turn it on, nothing listens on the network.

## Sequence: pairing a phone

```
Phone                         Remote API                    TV
  │ GET /v1/hello ───────────▶│                              │
  │◀── name "Laptop", id, api 1                              │
  │ POST /v1/pair/request ───▶│ new code 482915, 2 min ─────▶│ popup "Pair code 482 915"
  │   {phone: "Redmi Note 15"}│ (one code at a time)         │ + Phones screen if open
  │                           │                              │
  │  user types the code      │                              │
  │ POST /v1/pair/confirm ───▶│ code ok? (5 tries, then burnt)
  │   {code: "482915"}        │ token = 32 random bytes      │
  │                           │ phones.json += sha256(token) │
  │◀── {token, device id} ────│ ───────────────────────────▶ │ popup "Phone paired: Redmi Note 15"
  │ token → Keystore/Keychain │                              │
```

After that, every request carries `Authorization: Bearer <token>`. Unpairing (from either side) deletes the hash; the phone gets `401 UNPAIRED` and goes back to Welcome for that Batocera.

## Sequence: tapping Connect on the phone

```
Phone ── POST /v1/connect {server:"gr-99"} ──▶ Remote API ── job thread ──▶ batovpn connect gr-99
  │◀── 202 {job:"j7"}                              │
  │ every 1 s:  GET /v1/status?fast=1  ◀──────────▶│ ── batovpn status --json --fast  → "connecting"
  │ GET /v1/jobs/j7 → done | failed {LOGIN_REJECTED, "…"}
  └─ Home shows Connected (or the plain error message)
```

Connect takes up to 30 s, so it never blocks an HTTP request. This is the same job idea as `jobs.py` in the TV app, with an id the phone can ask about.

## Staying in sync

- **Polling, not push** (D-22). While the app is in front: status every 3 s, every 1 s while connecting, full status (IP, ping) every 15 s. In the background the app does nothing.
- The TV app polls the CLI on the same schedule, so a change on the phone appears on the TV within 3 s, and the other way round.
- Two remotes can act at once. The CLI makes that safe: settings writes are atomic **and locked**, so two changes at once both stick; a second `connect` while one is running exits with code **7 · busy** (HTTP 409) instead of restarting the tunnel; a `disconnect` cancels a running connect ([04](04-backend-and-cli.md#the-command-batovpn)).
- Popups still come from the tunnel hooks (D-14). Nothing changes there; a connect from the phone shows the same popup on the TV.

## Finding Batocera

1. **mDNS** (`_batovpn._tcp`, port 8645). When the API starts it writes `/etc/avahi/services/batovpn.service`; Batocera's avahi publishes it. The file is in RAM and is written again on every start.
2. **Sweep**, when mDNS finds nothing (some routers block it): `GET /v1/hello` on every address of the phone's /24, 32 at a time, 400 ms timeout, about 3 s in total.
3. **Typed address**, the last resort, as on the Find board.

Each Batocera has a stable random **id** (`config/remote/id`). The phone stores id + last address. If the address stops answering, the app searches again and matches by id, so a new DHCP address heals itself (the Can't reach board).

A Batocera with BatoVPN but **phone control off** doesn't answer at all. The Find board shows it as "Phone control is off" when avahi advertises the host (`_ssh._tcp` / `_smb._tcp` on a host named `BATOCERA`) but not `_batovpn._tcp`.

## Security

| Threat | Answer |
|---|---|
| Someone on the internet | Nothing listens unless phone control is on; the API rejects any source outside LAN ranges (the same ranges the kill switch allows) with 403; home routers don't forward 8645 |
| A guest on your Wi-Fi taps around | Needs a token; a token needs the code shown on the TV, i.e. being in the room |
| Guessing the code | 6 digits, 2 minutes, 5 wrong tries burn the code, one code at a time, pairing only when someone asks |
| A lost phone | Unpair it from the TV app (Phones screen) or `batovpn remote unpair ID` |
| Tokens stolen from Batocera's disk | Only SHA-256 hashes are stored (`config/remote/phones.json`, mode 600) |
| Sniffing the home Wi-Fi | **Not covered in v1**: plain HTTP, so someone already on your Wi-Fi with a sniffer can read the token. TLS with a self-signed certificate pinned at pairing is the planned fix (D-20) |

The worst a stolen token can do is what the phone can do: turn the VPN or kill switch off, switch server, change the Proton login. It cannot run commands; the API only maps fixed routes to fixed CLI arguments, never strings into a shell.

## The kill switch and the phone

The phone keeps working when the internet is blocked. The kill switch allows LAN traffic both ways, so the API answers and the phone can connect the VPN or lift the kill switch. This is the main reason to have the phone at all: fixing "Internet blocked" from the sofa.

One trap, the other way round: **a VPN on the phone** (Proton on Android, for example) can hide the LAN from the phone. Proton's "Allow LAN connections" setting fixes it; the Can't reach board will mention it.

## Principles kept

1. The backend is the source of truth; the phone never assumes state ([Architecture](02-architecture.md), principle 1).
2. Commands stay idempotent, so a retried request is harmless.
3. One door into the system: the API calls the CLI, never `iptables` or `openvpn`.
4. Only patterns that earn their place (D-08). New ones and why: **Adapter** (the API turns HTTP into `Backend` calls), **Repository** on the phone (paired Batoceras + tokens behind one store), **Fake client** on the phone for the same reason as `FakeBackend`.
