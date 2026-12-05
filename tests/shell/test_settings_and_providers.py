"""Settings, the provider contract, logins, and server file preparation."""

import os
import stat
import subprocess

from conftest import CLI, ROOT

PROVIDERS = sorted(p.stem for p in (ROOT / "backend" / "lib" / "providers").glob("*.sh"))
CONTRACT = ["provider_info", "provider_prepare", "provider_dns", "provider_server_meta", "provider_explain"]


def test_settings_roundtrip_and_windows_line_endings(sandbox):
    settings = sandbox.home / "config" / "settings.conf"
    settings.write_text("killswitch=on\r\nprovider=proton\r\n")
    assert sandbox.bash("setting_get killswitch").stdout.strip() == "on"
    sandbox.bash("setting_set killswitch off")
    assert sandbox.bash("setting_get killswitch").stdout.strip() == "off"
    assert settings.read_text().count("killswitch=") == 1
    assert "\r" not in settings.read_text()


def test_missing_setting_uses_default(sandbox):
    assert sandbox.bash("setting_get autoconnect").stdout.strip() == "off"
    assert sandbox.bash("setting_get provider").stdout.strip() == "generic"


def test_every_provider_implements_the_contract(sandbox):
    assert PROVIDERS, "no providers found"
    for provider in PROVIDERS:
        out = sandbox.bash(f'. "$PROVIDERS_DIR/{provider}.sh"; provider_missing_functions').stdout.strip()
        assert out == "", f"{provider} is missing: {out}"


def test_providers_json_lists_all_with_server_counts(sandbox):
    sandbox.run("provider", "proton", check=True)
    providers = {p["id"]: p for p in sandbox.json("providers", "--json")}
    assert set(providers) == set(PROVIDERS)
    assert providers["proton"]["servers"] == 2 and providers["proton"]["active"] is True
    assert providers["generic"]["servers"] == 1 and providers["generic"]["active"] is False


def test_proton_prepare_strips_scripts_and_adds_login(sandbox):
    src = sandbox.home / "servers" / "proton" / "gr-99.protonvpn.udp.ovpn"
    out = sandbox.tmp / "prepared.ovpn"
    sandbox.bash(f'provider_load proton; provider_prepare "{src}" "{out}"')
    text = out.read_text()
    assert "\r" not in text
    assert "update-resolv-conf" not in text
    assert "script-security" not in text
    assert f"auth-user-pass {sandbox.auth}" in text
    assert text.count("auth-user-pass") == 1
    assert "remote 185.159.157.4 1194" in text


def test_generic_prepare_adds_login_only_when_the_file_asks(sandbox):
    src = sandbox.home / "servers" / "generic" / "office.ovpn"
    out = sandbox.tmp / "prepared.ovpn"
    sandbox.bash(f'provider_load generic; provider_prepare "{src}" "{out}"')
    assert "auth-user-pass" not in out.read_text()


def test_proton_server_names_and_dns(sandbox):
    sandbox.run("provider", "proton", check=True)
    servers = {s["id"]: s for s in sandbox.json("servers", "--json")}
    assert servers["gr-99.protonvpn.udp"]["cc"] == "GR"
    assert servers["gr-99.protonvpn.udp"]["label"] == "Greece · gr-99"
    assert sandbox.bash("provider_load proton; provider_dns").stdout.strip() == "10.2.0.1"
    assert sandbox.bash("provider_load generic; provider_dns").stdout.strip() == "pushed"


def test_unknown_provider_falls_back_to_generic(sandbox):
    (sandbox.home / "config" / "settings.conf").write_text("provider=nope\n")
    status = sandbox.json("status", "--json", "--fast")
    assert status["provider"] == "generic"


def test_explanations_are_plain_language(sandbox):
    out = sandbox.bash('provider_load proton; provider_explain "AUTH: Received control message: AUTH_FAILED"').stdout
    assert "OpenVPN / IKEv2 login" in out
    out = sandbox.bash('provider_load generic; provider_explain "TLS Error: TLS key negotiation failed"').stdout
    assert "Try another server" in out


def test_doctor_reports_no_problems_for_good_files(sandbox):
    proc = sandbox.run("doctor")
    assert proc.returncode == 0, proc.stdout
    assert "no problems found" in proc.stdout


def test_concurrent_setting_writes_are_all_kept(sandbox):
    # The TV and a phone changing different settings at once.
    proc = sandbox.bash("for i in $(seq 1 20); do setting_set key$i v$i & done; wait")
    assert proc.returncode == 0, proc.stderr
    text = (sandbox.home / "config" / "settings.conf").read_text()
    for i in range(1, 21):
        assert f"key{i}=v{i}\n" in text
    assert not (sandbox.run_dir / "settings.lock").exists()


def test_name_defaults_to_the_hostname_and_can_be_changed(sandbox):
    hostname = subprocess.run(["uname", "-n"], capture_output=True, text=True).stdout.strip()
    assert sandbox.run("name", check=True).stdout.strip() == hostname
    sandbox.run("name", "Living room", check=True)
    assert sandbox.json("status", "--json", "--fast")["name"] == "Living room"
    assert sandbox.run("name", "x" * 65).returncode == 2


def test_status_has_what_the_phone_needs(sandbox):
    status = sandbox.json("status", "--json", "--fast")
    assert status["popups"] is True
    assert status["remote"] == {"enabled": False, "phones": 0}
    phones = sandbox.home / "config" / "remote" / "phones.json"
    phones.parent.mkdir(parents=True)
    phones.write_text('[{"id":"a","token_sha256":"x"},{"id":"b","token_sha256":"y"}]')
    assert sandbox.json("status", "--json", "--fast")["remote"]["phones"] == 2


def test_login_is_read_from_stdin_and_kept_private(sandbox):
    sandbox.auth.unlink()
    providers = {p["id"]: p for p in sandbox.json("providers", "--json")}
    assert providers["proton"]["has_login"] is False
    proc = subprocess.run(["bash", str(CLI), "login", "proton"], input="new-user\r\nnew-pass\r\n",
                          env=sandbox.env, capture_output=True, text=True, timeout=30)
    assert proc.returncode == 0, proc.stderr
    assert sandbox.auth.read_text() == "new-user\nnew-pass\n"
    if os.name == "posix":
        assert stat.S_IMODE(sandbox.auth.stat().st_mode) == 0o600
    providers = {p["id"]: p for p in sandbox.json("providers", "--json")}
    assert providers["proton"]["has_login"] is True
    assert providers["generic"]["has_login"] is False


def test_login_needs_both_lines(sandbox):
    proc = subprocess.run(["bash", str(CLI), "login", "proton"], input="only-user\n",
                          env=sandbox.env, capture_output=True, text=True, timeout=30)
    assert proc.returncode == 2
    assert sandbox.auth.read_text() == "user\npass\n"  # the old login is untouched
