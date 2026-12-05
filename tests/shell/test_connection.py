"""Connect, disconnect, the kill switch rule, DNS and popups, end to end."""

import os
import signal
import subprocess
import time


def connect_proton(sandbox, *args):
    sandbox.run("provider", "proton", check=True)
    return sandbox.run("connect", *args)


def test_connect_sets_proton_dns_and_announces(sandbox):
    proc = connect_proton(sandbox, "gr-99.protonvpn.udp")
    assert proc.returncode == 0, proc.stderr
    status = sandbox.json("status", "--json")
    assert status["vpn"] == "on"
    assert status["server"] == "gr-99.protonvpn.udp"
    assert status["public_ip"] == "185.159.157.12"
    assert sandbox.dns() == "10.2.0.1"
    assert "VPN connected · Greece · gr-99" in sandbox.notifications()


def test_connect_remembers_the_server(sandbox):
    connect_proton(sandbox, "gr-99.protonvpn.udp")
    sandbox.run("disconnect", check=True)
    assert sandbox.json("status", "--json", "--fast")["server"] == "gr-99.protonvpn.udp"


def test_disconnect_restores_dns(sandbox):
    connect_proton(sandbox)
    sandbox.run("disconnect", check=True)
    assert sandbox.json("status", "--json", "--fast")["vpn"] == "off"
    assert sandbox.dns() == "192.168.1.1"


def test_kill_switch_is_applied_before_the_tunnel(sandbox):
    sandbox.run("killswitch", "on", check=True)
    log = (sandbox.state / "iptables.log").read_text()
    assert "-A BATOVPN_KS -j DROP" in log
    assert "-A BATOVPN_KS -o tun+ -j ACCEPT" in log
    assert sandbox.ks_active()


def test_disconnect_never_lifts_the_kill_switch(sandbox):
    sandbox.run("killswitch", "on", check=True)
    connect_proton(sandbox)
    sandbox.run("disconnect", check=True)
    assert sandbox.ks_active()
    status = sandbox.json("status", "--json", "--fast")
    assert status["killswitch"] == {"enabled": True, "active": True}
    assert "VPN disconnected · internet blocked" in sandbox.notifications()


def test_only_killswitch_off_lifts_it(sandbox):
    sandbox.run("killswitch", "on", check=True)
    sandbox.run("killswitch", "off", check=True)
    assert not sandbox.ks_active()


def test_kill_switch_allows_the_vpn_servers(sandbox):
    sandbox.run("provider", "proton", check=True)
    sandbox.run("killswitch", "on", check=True)
    log = (sandbox.state / "iptables.log").read_text()
    assert "-A BATOVPN_KS -d 185.159.157.4 -j ACCEPT" in log


def test_rejected_login_exits_4_and_keeps_the_kill_switch(sandbox):
    sandbox.run("killswitch", "on", check=True)
    sandbox.flag("auth_fail")
    proc = connect_proton(sandbox)
    assert proc.returncode == 4
    assert "OpenVPN / IKEv2 login" in proc.stderr
    assert sandbox.ks_active()
    status = sandbox.json("status", "--json", "--fast")
    assert status["last_error"]["code"] == "AUTH_FAILED"
    assert "Login rejected · check your login" in sandbox.notifications()


def test_no_network_exits_3_and_keeps_the_kill_switch(sandbox):
    sandbox.run("killswitch", "on", check=True)
    sandbox.flag("offline")
    proc = connect_proton(sandbox)
    assert proc.returncode == 3
    assert sandbox.ks_active()


def test_missing_login_exits_6(sandbox):
    sandbox.auth.unlink()
    proc = connect_proton(sandbox)
    assert proc.returncode == 6
    assert "auth.txt" in proc.stderr


def test_timeout_exits_5(sandbox):
    sandbox.flag("never_up")
    sandbox.env["BATOVPN_CONNECT_TIMEOUT"] = "2"
    proc = connect_proton(sandbox)
    assert proc.returncode == 5


def test_a_drop_is_announced_but_a_requested_disconnect_is_not(sandbox):
    connect_proton(sandbox)
    pid = (sandbox.run_dir / "openvpn.pid").read_text().strip()
    os.kill(int(pid), signal.SIGTERM)
    time.sleep(1)
    assert "VPN dropped · normal internet" in sandbox.notifications()
    assert sandbox.dns() == "192.168.1.1"


def test_switching_provider_reconnects(sandbox):
    connect_proton(sandbox)
    sandbox.run("provider", "generic", check=True)
    status = sandbox.json("status", "--json", "--fast")
    assert status["provider"] == "generic"
    assert status["vpn"] == "on"
    assert status["server"] == "office"


def test_checks_report_in_order(sandbox):
    connect_proton(sandbox)
    checks = sandbox.json("checks", "--json")
    assert [c["name"] for c in checks] == ["Network", "Provider server", "Login", "Tunnel", "DNS", "Kill switch"]
    assert checks[3]["ok"] is True and checks[4]["ok"] is True


def test_boot_with_kill_switch_but_no_autoconnect_warns(sandbox):
    sandbox.run("killswitch", "on", check=True)
    sandbox.run("start", check=True)
    deadline = time.time() + 5
    while time.time() < deadline and "Internet blocked · kill switch on" not in sandbox.notifications():
        time.sleep(0.2)
    assert "Internet blocked · kill switch on" in sandbox.notifications()
    assert sandbox.ks_active()


# Cancelling, and one connect at a time -------------------------------------

def connecting(sandbox, timeout="20"):
    """A proton connect that never comes up, running in the background."""
    sandbox.run("provider", "proton", check=True)
    sandbox.flag("never_up")
    sandbox.env["BATOVPN_CONNECT_TIMEOUT"] = timeout
    proc = sandbox.spawn("connect")
    sandbox.wait_for(sandbox.run_dir / "openvpn.pid")
    return proc


def test_disconnect_cancels_a_running_connect_at_once(sandbox):
    proc = connecting(sandbox)
    started = time.time()
    sandbox.run("disconnect", check=True)
    out, err = proc.communicate(timeout=10)
    assert proc.returncode == 0, err
    assert "connect cancelled" in out
    assert time.time() - started < 8  # not the 20 s connect timeout
    assert sandbox.json("status", "--json", "--fast")["vpn"] == "off"


def test_a_disconnect_during_the_network_wait_is_not_lost(sandbox):
    sandbox.run("provider", "proton", check=True)
    sandbox.flag("offline")
    sandbox.env["BATOVPN_ROUTE_TIMEOUT"] = "10"
    proc = sandbox.spawn("connect")
    time.sleep(1)
    sandbox.run("disconnect", check=True)
    sandbox.flag("offline", on=False)  # the network comes back: connect must not go ahead
    out, err = proc.communicate(timeout=15)
    assert proc.returncode == 0, err
    assert "connect cancelled" in out
    assert not (sandbox.state / "openvpn_config").exists()
    assert sandbox.json("status", "--json", "--fast")["vpn"] == "off"


def test_a_second_connect_or_provider_switch_is_refused_as_busy(sandbox):
    proc = connecting(sandbox)
    try:
        for args in (("connect",), ("provider", "generic")):
            second = sandbox.run(*args)
            assert second.returncode == 7, second.stderr
            assert "already connecting" in second.stderr
    finally:
        sandbox.run("disconnect")
        proc.communicate(timeout=10)
    assert not (sandbox.run_dir / "connect.lock").exists()


def test_a_lock_left_by_a_crashed_connect_is_taken_over(sandbox):
    dead = subprocess.Popen(["true"])
    dead.wait()
    sandbox.run_dir.mkdir(parents=True, exist_ok=True)
    (sandbox.run_dir / "connect.lock").write_text(f"{dead.pid}\n")
    proc = connect_proton(sandbox)
    assert proc.returncode == 0, proc.stderr
    assert not (sandbox.run_dir / "connect.lock").exists()


def test_openvpn_exiting_on_its_own_fails_fast(sandbox):
    proc = connecting(sandbox)
    pid = (sandbox.run_dir / "openvpn.pid").read_text().strip()
    os.kill(int(pid), signal.SIGTERM)
    out, err = proc.communicate(timeout=10)
    assert proc.returncode == 6
    assert "openvpn stopped" in err


# Kill switch and popups ------------------------------------------------------

def test_kill_switch_keeps_the_local_network_and_mdns_reachable(sandbox):
    sandbox.run("killswitch", "on", check=True)
    log = (sandbox.state / "iptables.log").read_text()
    for rule in ("iptables -A BATOVPN_KS -d 192.168.0.0/16 -j ACCEPT",
                 "iptables -A BATOVPN_KS -d 169.254.0.0/16 -j ACCEPT",
                 "iptables -A BATOVPN_KS -d 224.0.0.0/4 -j ACCEPT",  # mDNS: phones find Batocera
                 "ip6tables -A BATOVPN_KS -d fe80::/10 -j ACCEPT",
                 "ip6tables -A BATOVPN_KS -d fc00::/7 -j ACCEPT",
                 "ip6tables -A BATOVPN_KS -d ff02::/16 -j ACCEPT"):
        assert rule in log
    assert log.index("-d 224.0.0.0/4") < log.index("iptables -A BATOVPN_KS -j DROP")


def test_popups_off_silences_the_tv(sandbox):
    sandbox.run("popups", "off", check=True)
    connect_proton(sandbox)
    sandbox.run("disconnect", check=True)
    assert sandbox.notifications() == []
    assert sandbox.json("status", "--json", "--fast")["popups"] is False
