# 08 · Setup history

What was done by hand on the Batocera laptop (Batocera 44, x86_64, exFAT data partition), and what each problem taught the design.

## 1 · Getting the Proton files

In the Proton VPN dashboard → Downloads → OpenVPN configuration files: platform **GNU/Linux**, protocol **UDP**, **Standard server configs**, server `gr-99`. The login comes from Account → **OpenVPN / IKEv2 username**, which is different from the Proton account password.

## 2 · Placing the files

Over the network share (`G:` = `\\BATOCERA\share`):

```
G:\system\openvpn\gr-99.protonvpn.udp.ovpn
G:\system\openvpn\gr-99.protonvpn.udp.ovpn-auth.txt    (username, password)
```

The `.ovpn` file's `auth-user-pass` line points to that auth file.

## 3 · Problems and fixes

| Symptom | Cause | Fix | Lesson for BatoVPN |
|---|---|---|---|
| Login would fail | `auth.txt` saved with Windows line endings (CRLF) | Converted to LF | `config.sh` strips `\r` on read |
| No `vpn.log` at all | The service never ran OpenVPN; script expected `proton.ovpn` | Pointed the script at the real filename | Find files by folder, not by fixed name |
| `bash: batocera: command not found` | Typo `batocera` instead of `batocera-services` | Retyped | The app removes the need to type commands |
| `Options error: --up script fails … update-resolv-conf: No such file` | Proton files call a script Batocera lacks | Deleted the `up`/`down` lines with `sed` | `provider_prepare` does this automatically (D-02) |
| `sed: unterminated 's' command` | Extra `s` in `'s/^up /d'` | Used `'/^up /d'` | Same |
| No `#` key on the keyboard | Keyboard layout | Delete the lines instead of commenting them out | Same |
| `tail: cannot open …/sytem/…` | Typo `sytem` | Used a relative path | Same |
| Looked frozen after `start` | OpenVPN printed a warning over the prompt | Press Enter | The app shows *Connecting…* instead |
| `2&1` instead of `2>&1` | Typo in the DNS hook line | Fixed before running | Same |

Result: `Initialization Sequence Completed`, and `/etc/resolv.conf` shows `nameserver 10.2.0.1`.

## 4 · Kill switch

A rewritten service added iptables rules applied **before** the tunnel at boot, allowing only loopback, `tun+`, the LAN, DHCP and the Proton server. Test: kill OpenVPN, then `curl -m 5 ipinfo.io` should fail.

## 5 · Interim controls

A zip with `vpnctl` (on/off, kill switch, status, popups via `http://127.0.0.1:1234/notify`), a thin `protonvpn` service, and three Ports entries: **VPN - On Off**, **VPN - Kill Switch**, **VPN - Status**. Install by unzipping into `G:\`, then Main menu → Game settings → Update gamelists.

Note: these interim scripts still lift the kill switch on disconnect. BatoVPN changes that (decision D-04).

## 6 · Commands worth remembering

```bash
batocera-services list                 # protonvpn should show *
batocera-services start protonvpn
tail -5 /userdata/system/openvpn/vpn.log
cat /etc/resolv.conf                   # nameserver 10.2.0.1 when connected
curl ipinfo.io                         # Proton IP, Greece
```

## 7 · Raspberry Pi 5 notes

The ARM build lacks `/dev/net/tun`; the service creates it (`mkdir -p /dev/net && mknod /dev/net/tun c 10 200`). Everything else is the same.
