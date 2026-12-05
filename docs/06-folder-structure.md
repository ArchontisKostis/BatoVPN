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
    │   ├── config.sh  tunnel.sh  killswitch.sh  dns.sh
    │   ├── servers.sh  status.sh  notify.sh
    │   ├── provider.sh          loads the active provider
    │   ├── hooks/up.sh down.sh  OpenVPN events → DNS, popups
    │   └── providers/
    │       ├── generic.sh       any .ovpn
    │       └── proton.sh        Proton overrides
    ├── app/                     the Python UI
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
│   ├── install.sh                copy into place + migrate old setup
│   └── package.sh                build the zip for the share
└── tests/                        shellcheck · pytest (FakeBackend) · provider contract
```

## Migration from the current setup

The current working setup uses `system/openvpn/` and `system/services/protonvpn`. `install.sh` will:

1. Move `system/openvpn/*.ovpn` → `system/batovpn/servers/proton/`.
2. Move the `*-auth.txt` login → `system/batovpn/config/providers/proton/auth.txt` (converting Windows line endings).
3. Translate `killswitch.on` → `killswitch=on` in `settings.conf`.
4. Disable and remove the old `protonvpn` service and the three interim Ports entries.
5. Enable the new `batovpn` service.
