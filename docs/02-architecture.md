# 02 · Architecture

![Architecture](images/Architecture.png)

## Layers

| Layer | Lives in | Responsibility | Talks to |
|---|---|---|---|
| **Batocera entry points** | `roms/ports/BatoVPN.sh`, `system/services/batovpn` | Start the app; start the VPN at boot | App, CLI |
| **App** (Python, pygame) | `system/batovpn/app/` | Screens, controller input, drawing | CLI, only through `common/backend.py` |
| **CLI** | `system/batovpn/bin/batovpn` | One command for everything; parses arguments, prints JSON | Core |
| **Core** | `system/batovpn/lib/{core,network,vpn}/*.sh` | Generic VPN mechanics, one job per file | Providers, system |
| **Providers** | `system/batovpn/lib/providers/*.sh` | Everything that differs between VPN services | Nothing above them |
| **System** | Linux + `config/`, `servers/`, `logs/` | openvpn, `tun0`, iptables, `resolv.conf`, popups, files | |

**Rule: calls only go downward.** A screen never runs a shell command. `killswitch.sh` never knows a UI exists. A provider never calls the CLI.

## The app

```
app/
├── main.py          starts pygame, runs the loop, owns the screen stack
├── jobs.py          worker thread + result queue for slow calls
├── input.py         table: raw controller buttons → actions (select, back, refresh, up, down)
├── theme.py         colors, fonts, spacing from the design
├── screens/         home.py · provider.py · servers.py · logs.py
└── widgets/         tile · toggle · button · hint_bar (plain draw functions)

common/             shared with the Remote API (D-26)
├── backend.py       Backend interface · BackendError · RealBackend (calls the CLI)
└── fake_backend.py  FakeBackend: the same JSON keys as the CLI, checked by a test
```

### The loop (about 30 times a second)

1. Read controller events → `input.py` turns them into actions.
2. Give the action to the **top screen** of the stack.
3. Collect finished jobs from the queue and update `state`.
4. Every few seconds, queue a `status` job.
5. Draw the top screen from `state`.

### Patterns that earn their place

| Pattern | Problem it solves | Without it |
|---|---|---|
| **Screen stack** (State pattern, lightly) | Four screens, each handling buttons differently; B means back | A growing `if screen == …` block in `main.py` |
| **Background jobs** (worker thread + queue) | Connect takes up to 30 s; pings and IP lookup take seconds | The UI freezes and ignores the controller, which looks like a crash on a TV |
| **Backend interface + Fake** (Adapter + dependency injection) | No openvpn or iptables on the Windows dev PC | Every UI tweak needs a copy to Batocera and a reboot |
| **Provider plugins** (Strategy) | Proton, any `.ovpn`, future VPNs differ in five specific ways | `if proton …` spread through every core script |

### Deliberately not used

| Candidate | Why not |
|---|---|
| Observer or event bus | The screen redraws from one `state` object every frame, so there's nothing to subscribe to |
| Widget class hierarchy (Composite) | Widgets are simple draw functions; classes would add nothing |
| Factory, Singleton, … | No problem for them to solve |

### Plain data instead of logic

- **Controller mapping:** a table in `input.py`. A different controller only changes the table.
- **Error messages:** each provider's `provider_explain` maps log lines to plain sentences. A new known error means one more line.

## The contract between app and backend

The app reads one JSON document. This is the only coupling between UI and system. (Comments below are for explanation only; the real output is plain JSON.)

```json
{
  "vpn": "on",                 // on | connecting | off
  "provider": "proton",
  "server": "gr-99",
  "server_meta": {"cc": "GR", "city": "Athens", "label": "Greece · gr-99"},
  "public_ip": "185.159.157.12",
  "uptime_s": 2530,
  "ping_ms": 18,
  "dns": "10.2.0.1",
  "killswitch": {"enabled": true, "active": true},
  "autoconnect": true,
  "last_error": null           // or {"code": "AUTH_FAILED", "message": "…"}
}
```

Because the contract is JSON from a CLI, the UI could be replaced (another toolkit, a web page) without touching the backend. v0.2 uses exactly this: the phone app reads the same document through the Remote API, see [10 · Mobile app](10-mobile-app.md).

## Sequence: pressing Connect

```
Player ─A─▶ Home screen ── connect() ──▶ jobs.py (worker thread)
             │ draws "Connecting…"            │
             │ (UI stays responsive)          ▼
             │                         backend.py ── batovpn connect gr-99 ──▶ CLI
             │                                                                  │
             │        servers.sh ── provider_prepare ──▶ /tmp/batovpn/active.ovpn
             │        killswitch.sh (if enabled) ──────▶ iptables
             │        tunnel.sh ── openvpn ────────────▶ tun0 up
             │        dns.sh ── provider_dns ──────────▶ resolv.conf
             │                                                                  │
             ◀── queue: "done" ◀── backend.py ◀────────────── exit code 0 ──────┘
             │
             └─ next status job: batovpn status --json ─▶ redraw "Connected"
```

## Principles

1. **The backend is the source of truth.** The app never remembers whether the VPN is on; it asks. A drop, or a change from SSH, never leaves the app out of sync.
2. **Commands are idempotent.** "Kill switch on" twice, or "disconnect" when already off, is harmless.
3. **Kill switch first, tunnel second.** Rules go up before OpenVPN starts, so nothing leaks during boot or reconnects.
4. **The kill switch has its own lifecycle.** Disconnect stops the tunnel and restores DNS, and that's all. Only turning the kill switch off removes its rules, so a disconnect, a drop or a failed connect never opens a gap.
5. **Separate what changes for different reasons:** code, settings, secrets, server files, logs, runtime state.
6. **Events come from the tunnel.** OpenVPN's `up` and `down` hooks call `notify.sh`, so popups appear for drops and boot connects too, not just for actions in the app.
