# 11 · Remote API

The HTTP API the phone talks to. It runs on Batocera, port **8645**, only while **Phone control** is on. The full contract is [`api/remote-v1.yaml`](api/remote-v1.yaml) (OpenAPI 3.1); this page is the readable version.

## Rules

- JSON in, JSON out, UTF-8. Paths start with `/v1`.
- Every route except `hello` and `pair/*` needs `Authorization: Bearer <token>`.
- Requests from outside LAN ranges get `403 NOT_LAN`: loopback plus the kill switch's own LAN list (`KS_LAN_RANGES`/`KS_LAN_RANGES6` in `killswitch.sh`: 10/8, 172.16/12, 192.168/16, 169.254/16, fc00::/7, fe80::/10; multicast never sends requests). One list, so the API never accepts what the kill switch would block, or the other way round.
- Each route maps to **one** fixed `Backend` method, so to one fixed `batovpn` argument list. Values from the request are checked against a pattern (`^[A-Za-z0-9._-]{1,64}$` for server and provider ids) and passed as separate arguments, never through a shell.
- Responses are exactly what the CLI prints with `--json`. The API adds nothing and keeps no state of its own about the VPN.

## Routes

| Method | Path | Auth | Calls | Returns |
|---|---|---|---|---|
| GET | `/v1/hello` | – | `version`, settings | `{service:"batovpn", id, name, version, api:[1], pairing:false}` |
| POST | `/v1/pair/request` | – | `pairing.request()` → popup | `202 {expires_in:120}` |
| POST | `/v1/pair/confirm` | – | `pairing.confirm(code, phone)` | `{token, phone_id, device}` (`device` is the `hello` document) |
| GET | `/v1/status?fast=1` | ✓ | `status --json [--fast]` | the status document ([02](02-architecture.md#the-contract-between-app-and-backend)) plus `name`, `popups`, `remote` |
| POST | `/v1/connect` `{server?}` | ✓ | `connect [SERVER]` in a job | `202 {job}` |
| POST | `/v1/disconnect` | ✓ | `disconnect` | `204` (also cancels a connect) |
| GET | `/v1/jobs/{id}` | ✓ | – | `{state: running·done·failed, error?}` |
| PUT | `/v1/killswitch` `{on}` | ✓ | `killswitch on·off` | `204` |
| PUT | `/v1/autoconnect` `{on}` | ✓ | `autoconnect on·off` | `204` |
| PUT | `/v1/popups` `{on}` | ✓ | `popups on·off` | `204` |
| GET | `/v1/servers?ping=1` | ✓ | `servers --json [--ping]` | list |
| PUT | `/v1/server` `{id}` | ✓ | `server ID` | `204` |
| GET | `/v1/providers` | ✓ | `providers --json` | list, with `needs_login` and `has_login` |
| PUT | `/v1/provider` `{id}` | ✓ | `provider ID` in a job | `202 {job}` |
| PUT | `/v1/providers/{id}/login` `{username,password}` | ✓ | `login ID`, both lines on stdin | `204` |
| GET | `/v1/checks` | ✓ | `checks --json` | list |
| GET | `/v1/log?lines=50` | ✓ | `log --lines N` | `{lines:[…]}` (max 200) |
| GET | `/v1/phones` | ✓ | `pairing.phones()` | `[{id,name,paired_at,last_seen,this:true?}]` |
| DELETE | `/v1/phones/{id}` | ✓ | `pairing.unpair(id)` | `204` |

## Errors

Every error is `{"error": {"code": "…", "message": "…"}}`. The message is the CLI's own sentence (already plain, from `provider_explain`), so the phone shows it as is.

| CLI exit | HTTP | `code` | Phone shows |
|---|---|---|---|
| 2 | 400 | `BAD_REQUEST` | "Something went wrong" + message (a bug) |
| 3 | 503 | `NO_NETWORK` | "Batocera has no network" |
| 4 | 422 | `LOGIN_REJECTED` | message, link to Provider |
| 5 | 504 | `TIMEOUT` | message, link to Checks |
| 6 | 409 | `CONFIG` | message, link to Checks |
| 7 | 409 | `BUSY` | "Already connecting" |
| – | 401 | `UNPAIRED` | "This phone was unpaired", back to Welcome for this Batocera |
| – | 403 | `NOT_LAN` | – |
| – | 410 | `CODE_EXPIRED` | Pair: "The code expired, ask for a new one" |
| – | 422 | `CODE_WRONG` | Pair: "Wrong code, N tries left" |
| – | 429 | `TOO_MANY_TRIES` / `PAIRING_BUSY` | Pair: wait message |

## CLI additions

Small, and each one is useful from SSH too. Done (phase 8): `popups`, `login`, `name`, exit 7, the `status` and `providers` fields. To do (phase 10): `remote …`.

| Command | Why |
|---|---|
| `batovpn popups on\|off` | Settings board: "Popups on the TV". `notify()` returns early when off |
| `batovpn login ID` | Provider board: save the Proton login from the phone. Reads username and password from stdin (never in `ps`), writes `auth.txt` with mode 600 |
| `batovpn name [NAME]` | The name phones show ("Laptop", "Raspberry Pi 5"). Default: the hostname |
| `batovpn remote on\|off\|status` | Phone control |
| `batovpn remote pair-code [--json]` | Start pairing from the TV; prints the code and seconds left |
| `batovpn remote phones [--json]`, `remote unpair ID` | For the TV Phones screen and SSH |
| exit code **7 · busy** | A connect or provider switch is already running (`/tmp/batovpn/connect.lock` held by a live process); `disconnect` cancels it |
| `status --json` adds `name`, `popups`, `remote:{enabled, phones}` | One read fills the phone's Home and Settings |
| `providers --json` adds `has_login` | Provider board: "login saved" |

`remote …` subcommands forward to `python3 -m remote.cli`, so pairing logic exists once, in Python, and the TV app still only talks to the CLI.

## Files on Batocera

```
system/batovpn/config/remote/
├── id             stable random id of this Batocera (created once)
└── phones.json    [{id, name, token_sha256, paired_at, last_seen}]   mode 600
/tmp/batovpn/
├── remote.pid     the running API
└── pair.json      the current code, its expiry and tries left      mode 600
/etc/avahi/services/batovpn.service   written on every start (RAM)
```

## Server code (`remote/`)

| File | Job |
|---|---|
| `__main__.py` | `python3 -m remote [--fake SCENARIO] [--port 8645] [--host 0.0.0.0]` |
| `server.py` | `ThreadingHTTPServer`, LAN check, JSON parsing, size limit (16 KB), error envelope |
| `routes.py` | The route table above as data: method, path pattern, auth yes/no, handler |
| `handlers.py` | One short function per route: validate, call `Backend`, shape the reply |
| `jobs.py` | Runs long calls (`connect`, `provider`) on a worker thread; results by id, in memory (the API is one process; if it restarts, the phone falls back to reading status) |
| `pairing.py` | Codes, attempts, tokens, `phones.json`; constant-time comparisons |
| `discovery.py` | Writes and removes the avahi service file; data for `/v1/hello` |
| `cli.py` | `batovpn remote …` subcommands |

Python standard library only (D-18): `http.server`, `json`, `secrets`, `hashlib`, `hmac`, `threading`, `ipaddress`.

## Testing

- **Unit:** `pairing.py` (expiry, five tries, hashing, unpair), route table (every route has a handler and a contract entry), LAN check.
- **API against `FakeBackend`:** every route, every error code, auth on and off.
- **End to end:** API → real CLI → the fake system already in `tests/shell/fakes` (fake `iptables`, `openvpn`, `curl`), e.g. phone connect, then TV sees `vpn: on`.
- **Contract:** every response in the tests is validated against `remote-v1.yaml`.
