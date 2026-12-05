# BatoVPN usage guide

BatoVPN puts your VPN on Batocera's Ports menu: connect with one button, choose a provider and server, and keep a kill switch on so nothing leaks, all with a controller.

![Home, connected](images/app/home-connected.png)

## What you need

- Batocera 44 or newer, on a PC or a Raspberry Pi
- A VPN account that offers OpenVPN files: **Proton VPN** works out of the box, and any other OpenVPN service works with the *Generic OpenVPN* provider
- A PC on the same network, to copy files to Batocera's share (`\\BATOCERA\share`)

## 1 · Install

1. Download `batovpn-<version>.zip` from [Releases](https://github.com/ArchontisKostis/batovpn/releases).
2. On your PC, open `\\BATOCERA\share` (in Windows Explorer, type it in the address bar).
3. Unzip the file **into the share**, merging folders. It adds:
   - `system\batovpn\` (the app)
   - `system\services\batovpn` (the boot service)
   - `roms\ports\BatoVPN.sh` (the menu entry)
4. On Batocera: **Main menu → System settings → Services → batovpn → ON**.
5. **Main menu → Game settings → Update gamelists**. **BatoVPN** now appears under **Ports**.

**Coming from the earlier manual setup** (files in `system\openvpn`)? Nothing to do. BatoVPN moves your server files, login and kill switch setting into its own folders the first time it runs, and retires the old `protonvpn` service and the three old *VPN - …* Ports entries.

**Prefer a terminal?** Over SSH (`ssh root@batocera.local`, default password `linux`), run:

```
curl -fsSL https://raw.githubusercontent.com/ArchontisKostis/batovpn/main/scripts/get.sh | bash
```

It downloads the latest release, installs it, migrates the earlier setup and enables the service in one go. To install a specific version, put `BATOVPN_VERSION=0.1.0` before `bash`.

## 2 · Add your servers and login

### Proton VPN

1. In the Proton dashboard: **Downloads → OpenVPN configuration files**, platform **GNU/Linux**, protocol **UDP**, **Standard server configs**. Download one or more servers.
2. Copy the `.ovpn` files to `\\BATOCERA\share\system\batovpn\servers\proton\`. Use them as downloaded; BatoVPN cleans them automatically.
3. In Proton, **Account → OpenVPN / IKEv2 username**. This is **not** your account password.
4. Create `\\BATOCERA\share\system\batovpn\config\providers\proton\auth.txt` with the username on the first line and the password on the second. Windows line endings are fine.

### Any other OpenVPN service

1. Copy its `.ovpn` files to `\\BATOCERA\share\system\batovpn\servers\generic\`.
2. If it needs a username and password, put them in `config\providers\generic\auth.txt` the same way.
3. In the app, choose **Provider → Generic OpenVPN**.

## 3 · The Home screen

Open **Ports → BatoVPN**. The left card shows your state; the tiles on the right are your settings.

| Button | Does |
|---|---|
| **D-pad** | Move the orange highlight |
| **A** | Select: connect, disconnect, toggle, open |
| **B** | Back; on Home, exit to Batocera |
| **Y** | Refresh |

Home is always in one of three states:

| State | Means | Your internet |
|---|---|---|
| **Connected** (green) | The VPN is up | Goes through the VPN |
| **Not protected** (white) | VPN off, kill switch off | Normal, not protected |
| **Internet blocked** (orange) | VPN off, kill switch on | Only your local network works |

![Not protected](images/app/home-not-protected.png)

![Internet blocked](images/app/home-internet-blocked.png)

## 4 · Connect and disconnect

- **Connect:** highlight the big button and press **A**. While it connects, Home shows *Connecting…*; you can keep using the menu, or press A again to cancel.
- **Connected:** the card shows the server, your public IP, uptime, ping and DNS.
- **Disconnect:** press **A** on *Disconnect*. If the kill switch is on, Home switches to **Internet blocked**. That's intended, see below.

## 5 · The kill switch

![Kill switch](images/app/home-kill-switch-focused.png)

With the kill switch **on**, nothing reaches the internet unless the VPN is up. Your local network still works (the share, controllers, streaming on your LAN).

- It's applied **before** the VPN starts, including at boot, so nothing leaks while connecting.
- It **stays on** when you disconnect, when the VPN drops and when a connection fails.
- **The only way to lift it is to turn it off**: highlight **Kill switch** and press **A**.

While you're disconnected with the kill switch on, anything that needs the internet won't work: scraping, updates, RetroAchievements, netplay. Connect, or turn the kill switch off.

## 6 · Connect at boot

Turn on **Connect at boot** and BatoVPN connects as soon as Batocera is online, in the background, without opening the app. With the kill switch also on, the internet is blocked from the very start until the VPN is up.

If the kill switch is on but Connect at boot is off, Batocera starts with the internet blocked and tells you with a popup.

## 7 · Change server

![Server picker](images/app/servers.png)

**Server** lists the active provider's `.ovpn` files with their country and measured ping; the current one is ticked. Press **A** on a server to connect to it. Added new files? Press **Y** to refresh.

## 8 · Change provider

![Provider picker](images/app/providers.png)

**Provider** lists every provider BatoVPN found. Choosing another one disconnects, switches, and connects to that provider's last-used server. Each provider keeps its own servers and login.

## 9 · Popups

BatoVPN tells you what happened through Batocera's own popups, even when the app isn't open:

| Popup | When |
|---|---|
| **VPN connected · Greece · gr-99** | The tunnel came up |
| **VPN disconnected · internet blocked** | You disconnected with the kill switch on |
| **VPN disconnected** | You disconnected with the kill switch off |
| **VPN dropped · internet blocked** | The connection dropped (it keeps retrying) |
| **Login rejected · check your login** | The provider refused your username or password |
| **Internet blocked · kill switch on** | Boot with the kill switch on and Connect at boot off |

During a game, Batocera shows popups when you exit the game.

## 10 · Troubleshooting

![Logs and troubleshooting](images/app/logs.png)

**Logs and troubleshooting** runs six checks in order (Network, Provider server, Login, Tunnel, DNS, Kill switch) and shows the end of the VPN log. Known errors are explained in plain words at the bottom.

- **Restart VPN** reconnects.
- **Save log** keeps a copy in `system\batovpn\logs\` that you can open on your PC.
- **Y** runs the checks again.

![Login rejected](images/app/home-login-rejected.png)

![Login rejected, checks](images/app/logs-login-rejected.png)

### Common problems

| Problem | Fix |
|---|---|
| **"Wrong OpenVPN username or password"** | Use the OpenVPN / IKEv2 login from your Proton account, not your account password. Check `auth.txt` has exactly two lines |
| **No internet at all** | The kill switch is on and the VPN is off. Connect, or turn the kill switch off |
| **"No server files for this provider yet"** | Copy `.ovpn` files into `system\batovpn\servers\<provider>\` and press **Y** |
| **"Could not reach the server"** | Try another server; check the PC's network |
| **"No network"** | Connect Wi-Fi or Ethernet in Batocera's network settings first |
| **BatoVPN isn't in Ports** | Main menu → Game settings → Update gamelists |
| **Doesn't connect at boot** | Main menu → System settings → Services → batovpn must be ON, and Connect at boot ON in the app |
| **Slow games online / high ping** | Pick a server close to you (lowest ping in the server list) |

## 11 · From a terminal (SSH)

Everything the app does, the `batovpn` command does too:

```bash
batovpn() { bash /userdata/system/batovpn/bin/batovpn "$@"; }   # handy alias

batovpn status                 # where things stand
batovpn connect                # last server; or: batovpn connect gr-99.protonvpn.udp
batovpn disconnect             # the kill switch stays as it is
batovpn killswitch on|off
batovpn autoconnect on|off
batovpn popups on|off          # popups on the TV
batovpn servers                # * marks the current one
batovpn providers
batovpn provider generic
printf 'USER\nPASS\n' | batovpn login proton   # save a login without editing auth.txt
batovpn checks --json
batovpn log --lines 30
batovpn doctor                 # validates providers, server files and logins
```

Exit codes: `0` ok · `3` no network · `4` login rejected · `5` still connecting · `6` provider or config problem · `7` already connecting (disconnect cancels it).

**Locked out by the kill switch over SSH?** You're on the local network, so SSH still works: `batovpn killswitch off`.

## 12 · Where things live

```
system/batovpn/
├── servers/<provider>/*.ovpn           your server files
├── config/settings.conf                provider, servers, kill switch, connect at boot
├── config/providers/<provider>/auth.txt   logins, one per provider
└── logs/vpn.log                        the VPN log
```

## 13 · Update and uninstall

- **Update:** run the `curl … | bash` install command again, or unzip the new release into the share the same way. See [CHANGELOG.md](../CHANGELOG.md) for what changed. Your servers, logins and settings are kept.
- **Uninstall** (over SSH): `bash /userdata/system/batovpn/install.sh --uninstall` keeps your servers, logins and settings; `--purge` removes them too. It turns the kill switch off first.
- **Uninstall without a terminal:** turn the kill switch off in the app, disable the batovpn service in System settings → Services, then delete `system\batovpn`, `system\services\batovpn` and `roms\ports\BatoVPN.sh` from the share.
