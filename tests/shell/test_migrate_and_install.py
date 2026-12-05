"""Migration from the earlier manual setup, and install.sh."""

import subprocess

from conftest import ROOT


def make_old_setup(sandbox, killswitch=True):
    old = sandbox.userdata / "system" / "openvpn"
    old.mkdir(parents=True)
    (old / "gr-99.protonvpn.udp.ovpn").write_text("client\nremote 185.159.157.4 1194\nauth-user-pass x\n")
    (old / "gr-99.protonvpn.udp.ovpn-auth.txt").write_text("olduser\r\noldpass\r\n")
    if killswitch:
        (old / "killswitch.on").touch()
    service = sandbox.userdata / "system" / "services" / "protonvpn"
    service.parent.mkdir(parents=True)
    service.write_text("#!/bin/bash\n")
    ports = sandbox.userdata / "roms" / "ports"
    ports.mkdir(parents=True)
    for name in ("VPN - On Off.sh", "VPN - Kill Switch.sh", "VPN - Status.sh", "Other game.sh"):
        (ports / name).write_text("#!/bin/bash\n")
    return old


def test_migration_moves_everything_into_place(sandbox):
    sandbox.auth.unlink()
    old = make_old_setup(sandbox)
    proc = sandbox.run("migrate", check=True)
    assert "1 server file" in proc.stdout
    assert (sandbox.home / "servers" / "proton" / "gr-99.protonvpn.udp.ovpn").exists()
    assert sandbox.auth.read_text() == "olduser\noldpass\n"
    settings = (sandbox.home / "config" / "settings.conf").read_text()
    assert "killswitch=on" in settings and "provider=proton" in settings
    assert not old.exists() and old.with_name("openvpn.migrated").exists()
    assert not (sandbox.userdata / "system" / "services" / "protonvpn").exists()
    remaining = sorted(p.name for p in (sandbox.userdata / "roms" / "ports").iterdir())
    assert remaining == ["Other game.sh"]


def test_migration_raises_the_new_kill_switch_and_removes_the_old_chain(sandbox):
    make_old_setup(sandbox, killswitch=True)
    sandbox.run("migrate", check=True)
    log = (sandbox.state / "iptables.log").read_text()
    assert log.index("-I OUTPUT 1 -j BATOVPN_KS") < log.index("-D OUTPUT -j KILLSWITCH")


def test_any_command_migrates_first(sandbox):
    make_old_setup(sandbox)
    status = sandbox.json("status", "--json", "--fast")
    assert status["provider"] == "proton"


def test_migration_is_a_no_op_when_there_is_nothing_to_move(sandbox):
    proc = sandbox.run("migrate", check=True)
    assert proc.stdout == ""


def run_install(sandbox, *args):
    return subprocess.run(["bash", str(ROOT / "scripts" / "install.sh"), "--prefix", str(sandbox.userdata), *args],
                          env=sandbox.env, capture_output=True, text=True, timeout=60)


def test_install_and_uninstall_keep_user_files(sandbox):
    proc = run_install(sandbox)
    assert proc.returncode == 0, proc.stderr
    assert (sandbox.home / "bin" / "batovpn").exists()
    assert (sandbox.userdata / "roms" / "ports" / "BatoVPN.sh").exists()
    assert (sandbox.userdata / "system" / "services" / "batovpn").exists()
    assert "enable batovpn" in (sandbox.state / "services.log").read_text()

    proc = run_install(sandbox, "--uninstall")
    assert proc.returncode == 0, proc.stderr
    assert not (sandbox.home / "bin").exists()
    assert not (sandbox.userdata / "roms" / "ports" / "BatoVPN.sh").exists()
    assert sandbox.auth.exists()
    assert (sandbox.home / "servers" / "proton").exists()


def test_purge_removes_everything(sandbox):
    run_install(sandbox)
    proc = run_install(sandbox, "--purge")
    assert proc.returncode == 0, proc.stderr
    assert not sandbox.home.exists()


def test_package_mirrors_the_share(tmp_path):
    # A relative output folder, as CI passes it.
    proc = subprocess.run(["bash", str(ROOT / "scripts" / "package.sh"), "dist"], cwd=tmp_path,
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    names = subprocess.run(["unzip", "-Z1", proc.stdout.strip()], capture_output=True, text=True).stdout.split()
    for expected in ("system/batovpn/bin/batovpn", "system/batovpn/lib/providers/proton.sh",
                     "system/batovpn/app/main.py", "system/services/batovpn", "roms/ports/BatoVPN.sh"):
        assert expected in names
    assert not any("__pycache__" in n or n.endswith(".ovpn") or "auth.txt" in n for n in names)

