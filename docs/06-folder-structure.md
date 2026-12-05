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
    │   ├── config.sh  json.sh  tunnel.sh  killswitch.sh  dns.sh
    │   ├── servers.sh  status.sh  notify.sh  migrate.sh
    │   ├── provider.sh          loads the active provider
    │   ├── hooks/up.sh down.sh  OpenVPN events → DNS, popups
    │   └── providers/
    │       ├── generic.sh       any .ovpn
    │       └── proton.sh        Proton overrides
    ├── app/                     the Python UI
    ├── install.sh               SSH install, update, uninstall
    ├── VERSION
    ├── config/
    │   ├── settings.conf        provider, servers, killswitch, autoconnect
    │   └── providers/proton/auth.txt   login, kept apart
    ├── servers/
    │   ├── proton/              Proton .ovpn files
    │   └── generic/             any other .ovpn
    └── logs/vpn.log
/tmp/batovpn/                    runtime only: prepared .ovpn, DNS backup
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
│       ├── *.sh                  core
│       ├── provider.sh
│       ├── hooks/*.sh
│       └── providers/*.sh
├── app/
│   ├── main.py  backend.py  jobs.py  input.py  theme.py
│   ├── screens/                  home · provider · servers · logs
│   └── widgets/                  tile · toggle · button · hint_bar
├── integration/                  the two shims
├── scripts/
│   ├── install.sh                install, update, uninstall over SSH
│   ├── get.sh                    download the latest release and run its install.sh
│   ├── package.sh                build the zip for the share
│   └── screenshots.py            regenerate the docs screenshots
├── tests/                        pytest: backend against fake system tools, app with FakeBackend
├── .github/workflows/ci.yml      lint, test, package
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
