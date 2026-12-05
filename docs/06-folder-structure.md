# 06 · Folder structure

![Folders](images/Folders.png)

## On Batocera

Batocera only looks in two places: `roms/ports/` for the menu and `system/services/` for boot. Those get one-line shims; everything else lives in one folder.

```
/userdata/
├── roms/ports/
│   └── BatoVPN.sh               shim → opens the app
├── system/services/
│   └── batovpn                  shim → batovpn start / stop
└── system/batovpn/
    ├── bin/batovpn              the one command
    ├── lib/                     core, one job per file
    │   ├── load.sh              loads the core in order
    │   ├── core/                config.sh  json.sh  notify.sh
    │   ├── network/             tunnel.sh  killswitch.sh  dns.sh
    │   ├── vpn/                 provider.sh (loads the active provider)
    │   │                        servers.sh  status.sh  migrate.sh
    │   ├── hooks/up.sh down.sh  OpenVPN events → DNS, popups
    │   └── providers/
    │       ├── generic.sh       any .ovpn
    │       └── proton.sh        Proton overrides
    ├── app/                     the Python UI (TV)
    ├── common/                  backend.py, fake_backend.py: the CLI wrapper used by app/ and remote/
    ├── remote/                  the API for the phone, only runs with remote=on      (v0.2)
    ├── install.sh               SSH install, update, uninstall
    ├── VERSION
    ├── config/
    │   ├── settings.conf        provider, servers, killswitch, autoconnect
    │   ├── providers/proton/auth.txt   login, kept apart
    │   └── remote/              id, phones.json (token hashes)                     (v0.2)
    ├── servers/
    │   ├── proton/              Proton .ovpn files
    │   └── generic/             any other .ovpn
    └── logs/vpn.log
/tmp/batovpn/                    runtime only: prepared .ovpn, DNS backup,
                                 connect.lock, connect.cancel, settings.lock,
                                 remote.pid, pair.json (v0.2)
```

From Windows the same folder is at `\\BATOCERA\share\system\batovpn\`.

### What changes for what reason

| Folder | Changes when | Who edits it |
|---|---|---|
| `bin/`, `lib/`, `app/` | BatoVPN is updated | Installer only |
| `lib/providers/` | A provider is added | Maintainer |
| `config/settings.conf` | A setting is toggled | App or CLI |
| `config/providers/*/auth.txt` | A login changes | Maintainer |
| `servers/*/` | Server files are added | Maintainer |
| `config/remote/` | A phone is paired or unpaired | Remote API |
| `logs/` | Every connect | OpenVPN |
| `/tmp/batovpn/` | Every connect; wiped on reboot | Core |

## The repo (on the PC)

Location: `C:\Users\User\Documents\Work\repos\batovpn`, under git.

```
batovpn/
├── README.md
├── docs/                         these documents
├── backend/
│   ├── bin/batovpn
│   └── lib/
│       ├── load.sh
│       ├── core/  network/  vpn/ the core, grouped by role
│       ├── hooks/*.sh
│       └── providers/*.sh
├── app/                          TV app (pygame)
│   ├── main.py  jobs.py  input.py  theme.py
│   ├── screens/                  home · provider · servers · logs · phones (v0.2)
│   └── widgets/                  tile · toggle · button · hint_bar
├── common/                       backend.py · fake_backend.py (moved from app/)
├── remote/                       Remote API for the phone (v0.2), see 11-remote-api.md
│   ├── __main__.py  server.py  routes.py  handlers.py
│   └── jobs.py  pairing.py  discovery.py  cli.py
├── mobile/                       phone app, React Native + Expo (v0.2), see 12-mobile-client.md
│   ├── app/                      one file per screen
│   └── src/                      api · devices · state · ui
├── design/                       tokens.json + fonts, shared by app/ and mobile/ (v0.2)
├── integration/                  the two shims
├── dev/                          Docker container to run the real backend on a PC; cli.sh lets the app use it
├── scripts/
│   ├── install.sh                install, update, uninstall over SSH
│   ├── get.sh                    download the latest release and run its install.sh
│   ├── package.sh                build the zip for the share
│   └── screenshots.py            regenerate the docs screenshots
├── tests/                        pytest: backend against fake system tools, app with FakeBackend,
│                                 remote/ against FakeBackend and the fake system (v0.2)
├── .github/workflows/
│   ├── build.yml                 reusable: lint, test, package; mobile: typecheck, lint, jest (v0.2)
│   ├── ci.yml                    runs build on pushes to main and on pull requests
│   └── release.yml               on a v* tag: runs build, then publishes the GitHub release
└── CONTRIBUTING.md
```

## Migration from the current setup

The earlier setup used `system/openvpn/` and `system/services/protonvpn`. The first `batovpn` command (the boot service, the app or `install.sh`) runs `migrate`, which:

1. Copies `system/openvpn/*.ovpn` → `system/batovpn/servers/proton/`.
2. Copies the `*auth*.txt` login → `system/batovpn/config/providers/proton/auth.txt` (converting Windows line endings).
3. Translates `killswitch.on` → `killswitch=on` in `settings.conf`, and sets `provider=proton`, `autoconnect=on`.
4. Raises the new kill switch **before** removing the old `KILLSWITCH` chain, so there's no gap.
5. Disables and removes the old `protonvpn` service and the three interim Ports entries.
6. Renames `system/openvpn` to `system/openvpn.migrated` and enables the `batovpn` service.
