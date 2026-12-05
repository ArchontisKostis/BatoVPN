# Contributing to BatoVPN

Thanks for helping. This guide covers setting up, the rules the code follows, how to add a VPN provider, and how changes get in.

## Getting set up

You don't need Batocera to work on most of BatoVPN.

```bash
git clone <repo-url> batovpn && cd batovpn
pip install pygame pytest shellcheck-py      # or: pip install -e ".[dev]"
```

| Task | Command |
|---|---|
| Run the app on your PC with fake data | `python3 app/main.py --fake --windowed` |
| Try a specific situation | `python3 app/main.py --fake --windowed --scenario blocked` (`connected`, `off`, `blocked`, `auth_failed`, `offline`) |
| Render a screen to an image | `python3 app/main.py --fake --screen logs --screenshot logs.png` |
| Run all tests | `python3 -m pytest` |
| Lint the shell scripts | `shellcheck -x backend/bin/batovpn backend/lib/*.sh backend/lib/*/*.sh integration/*/* scripts/*.sh dev/cli.sh tests/shell/fakes/*` |
| Run the app against the real backend (Docker) | `docker compose -f dev/compose.yaml up -d --build`, then `python3 app/main.py --windowed --cli dev/cli.sh` |
| Build the release zip | `bash scripts/package.sh` (creates `dist/batovpn-<version>.zip`) |

In the windowed app, the keyboard stands in for a controller: arrow keys move, **Enter** = A, **Esc** = B, **R** = Y.

**On Windows:** the app and the Python tests run as-is. The backend tests need bash, so run them in WSL or Git Bash. The repo forces LF line endings (`.gitattributes`); don't override that, because Batocera can't run scripts with Windows line endings.

### Testing the real backend on a PC

`--fake` covers the screens. To exercise the real `batovpn` command, OpenVPN, DNS and the kill switch without a Batocera box, run the backend in the dev container. It's a small Debian box with OpenVPN 2.6 and iptables; the repo is mounted read-only, so edits apply at once.

1. Install Docker Desktop (on Windows, Git Bash or WSL also needs to be on `PATH`, because the app calls the CLI through `bash`).
2. Put your files where Batocera would have them, under `dev/userdata/` (git-ignored):
   - `dev/userdata/system/batovpn/servers/proton/*.ovpn`
   - `dev/userdata/system/batovpn/config/providers/proton/auth.txt`
3. Start the container: `docker compose -f dev/compose.yaml up -d --build`
4. Use it:
   - App: `python3 app/main.py --windowed --cli dev/cli.sh`
   - CLI: `bash dev/cli.sh status --json`, `bash dev/cli.sh connect`, `bash dev/cli.sh doctor`
   - Leak test: `bash dev/cli.sh killswitch on`, `bash dev/cli.sh disconnect`, then `docker exec batovpn-dev curl -m 5 ipinfo.io` must fail.
5. Stop it: `docker compose -f dev/compose.yaml down`

The kill switch, routes and DNS changes stay inside the container, so a kill switch bug can't cut your PC off the internet. Don't run the backend directly on your own Linux machine or in WSL for this: there it changes the real firewall. Popups are off in the container (`BATOVPN_NO_NOTIFY=1`) because there's no EmulationStation. The Ports launch, the boot service and Raspberry Pi specifics still need a real Batocera box (see below).

## How the code is organised

Read [docs/02-architecture.md](docs/02-architecture.md) first. In short:

```
app/ (Python UI) → common/backend.py → bin/batovpn (CLI, JSON) → lib/{core,network,vpn}/ (core) → lib/providers/*.sh → Linux
```

| Path | Responsibility |
|---|---|
| `app/main.py` | Game loop, screen stack, status polling |
| `common/backend.py` | The **only** place the app talks to the system. `RealBackend` calls the CLI. Shared with the Remote API |
| `common/fake_backend.py` | `FakeBackend`: same JSON keys as the CLI (`tests/shell/test_fake_matches_cli.py` checks) |
| `app/jobs.py` | Runs slow calls on worker threads |
| `app/input.py` | Buttons and keys → actions (tables, not logic) |
| `app/theme.py` | Colors, fonts, sizes |
| `app/screens/` | One file per screen |
| `app/widgets/` | Plain draw functions |
| `backend/bin/batovpn` | Argument parsing and command flow; exit codes |
| `backend/lib/load.sh` | Loads the core in dependency order |
| `backend/lib/core/config.sh` | Every path and setting |
| `backend/lib/core/{json,notify}.sh` | Helpers everything uses |
| `backend/lib/network/{tunnel,killswitch,dns}.sh` | Tunnel, firewall and DNS: one job each |
| `backend/lib/vpn/{servers,status,migrate}.sh` | One job each |
| `backend/lib/vpn/provider.sh` | Loads the active provider and checks its contract |
| `backend/lib/providers/*.sh` | One file per VPN provider |
| `backend/lib/hooks/` | OpenVPN up/down events: DNS and popups |
| `integration/` | The two one-line Batocera shims |

### Rules

1. **Calls only go downward.** Screens never run commands; they call `self.app.backend` through `self.app.run(...)`. Core scripts never check which provider is active; they call the contract functions.
2. **Never block the UI.** Anything that may take more than a frame (anything in `Backend`) runs as a job.
3. **The system is the source of truth.** The app reads `batovpn status --json`; it never keeps its own idea of whether the VPN is on.
4. **Backend commands are idempotent.** Running any command twice must be harmless.
5. **The kill switch has its own lifecycle.** Only `batovpn killswitch off` removes its rules. A disconnect, a drop or a failed connect never does. Tests enforce this.
6. **Paths come from `config.sh`.** Don't hard-code `/userdata/...` elsewhere (the two shims are the exception).
7. **Call scripts through `bash`.** Batocera's data partition is exFAT and doesn't keep the executable bit.
8. **Use tables instead of branches** for mappings: controller buttons, error messages.

Patterns we use, and the ones we deliberately don't, are listed in [docs/02-architecture.md](docs/02-architecture.md#patterns-that-earn-their-place). Please don't add one without a problem it solves.

## Adding a VPN provider

1. Create `backend/lib/providers/<id>.sh`:

   ```bash
   # shellcheck shell=bash
   # <id>.sh: <Provider name>. Overrides only what differs from generic.sh.
   . "$PROVIDERS_DIR/generic.sh"

   provider_info() {
     echo '{"id":"<id>","label":"<Provider name>","description":"<one line>","needs_login":true}'
   }
   provider_dns() { echo "10.x.x.x"; }        # or leave generic's "pushed"
   ```

   Override only what differs from `generic.sh`. The five contract functions are `provider_info`, `provider_prepare`, `provider_dns`, `provider_server_meta` and `provider_explain`; see [docs/03-providers.md](docs/03-providers.md).
2. Add a fixture server file under `tests/fixtures/servers/<id>/` (use documentation IP ranges such as `203.0.113.0/24`, never real credentials).
3. Add tests for what you overrode (see `tests/shell/test_settings_and_providers.py`). The contract test picks up the new file automatically.
4. Run `python3 -m pytest` and `bash backend/bin/batovpn doctor` against a sandbox, or on a Batocera box.

No change to the app, the CLI or the core should be needed. If one is, the contract is missing something; open an issue first.

## Tests

- `tests/shell/` runs the **real** backend scripts in a temporary folder with fake `iptables`, `openvpn`, `ip`, `curl` and others from `tests/shell/fakes/`. The `sandbox` fixture in `tests/conftest.py` sets this up.
- `tests/app/` drives the screens with `FakeBackend`, headless (`SDL_VIDEODRIVER=dummy`).
- Every bug fix comes with a test that fails without the fix.

### Testing on a Batocera box

1. `bash scripts/package.sh` and unzip `dist/batovpn-*.zip` into `\\BATOCERA\share`, or copy the repo over and run `bash scripts/install.sh` via SSH.
2. Over SSH, check `batovpn doctor`, `batovpn status --json` and `batovpn checks --json`.
3. Leak test with the kill switch on: `batovpn disconnect`, then `curl -m 5 ipinfo.io` must fail.
4. Reboot with **Connect at boot** on and check the popup and `batovpn status`.
5. Try it on a Raspberry Pi too if you touched `tunnel.sh` (ARM needs `/dev/net/tun` created).

## Commits and pull requests

We use [Conventional Commits](https://www.conventionalcommits.org/):

```
<type>(<optional scope>): <summary in the imperative, lower case, no period>

<optional body: what and why, wrapped at 72 columns>
```

| Type | For |
|---|---|
| `feat` | A new capability users notice |
| `fix` | A bug fix |
| `docs` | Documentation only |
| `test` | Tests only |
| `refactor` | Code change that neither fixes a bug nor adds a feature |
| `build` | Packaging and install scripts |
| `ci` | The CI workflow |
| `chore` | Anything else (repo setup, tooling) |

Scopes in use: `core`, `cli`, `providers`, `hooks`, `migrate`, `app`, `integration`. Breaking changes get a `!` (`feat(cli)!: …`) and a `BREAKING CHANGE:` footer.

Examples from this repo's history:

```
feat(providers): add provider contract with generic and Proton providers
fix(app): clear cached fonts when the app starts
build: add release packaging and SSH install script
```

**Branches:** `feat/<short-name>`, `fix/<short-name>`, `docs/<short-name>` from `main`.

**Before opening a pull request:**

- [ ] `python3 -m pytest` passes
- [ ] `shellcheck` is clean
- [ ] New behaviour has tests; bug fixes have a regression test
- [ ] Docs updated if behaviour, commands or folders changed (`docs/`, `docs/USAGE.md`)
- [ ] No `.ovpn` files, logins or real IPs committed (`.gitignore` blocks most of them)
- [ ] Commits follow Conventional Commits

## Releasing

1. Update `VERSION` and the version in `pyproject.toml`.
2. In `CHANGELOG.md`, move the *Unreleased* entries under `## [<version>] - <date>` and update the links at the bottom.
3. `chore(release): v<version>` commit, then `git tag v<version>` and `git push origin main v<version>`.

CI then runs the tests, builds `batovpn-<version>.zip` and publishes the GitHub release, using the changelog entry as the release notes. It fails if the tag doesn't match `VERSION` or the changelog has no entry for that version. `scripts/get.sh` always installs the latest release.

## Security

Never paste a real `auth.txt`, `.ovpn` file or public IP into an issue or pull request. If you find a way traffic can leak with the kill switch on, report it privately to the maintainer rather than in a public issue.
