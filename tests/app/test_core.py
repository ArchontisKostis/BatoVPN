"""Input mapping, background jobs and the real backend's parsing."""

import json
import os
import stat
import time

import pygame
import pytest

from app import input as inp
from common.backend import BackendError, RealBackend
from app.jobs import Jobs


@pytest.fixture(autouse=True)
def pygame_init():
    pygame.display.init()
    pygame.joystick.init()
    yield
    pygame.quit()


def key(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k)


def test_keyboard_and_controller_map_to_the_same_actions():
    i = inp.Input()
    assert i.translate(key(pygame.K_RETURN)) == inp.SELECT
    assert i.translate(key(pygame.K_ESCAPE)) == inp.BACK
    assert i.translate(pygame.event.Event(pygame.CONTROLLERBUTTONDOWN, button=pygame.CONTROLLER_BUTTON_A)) == inp.SELECT
    assert i.translate(pygame.event.Event(pygame.CONTROLLERBUTTONDOWN, button=pygame.CONTROLLER_BUTTON_B)) == inp.BACK
    assert i.translate(pygame.event.Event(pygame.CONTROLLERBUTTONDOWN, button=pygame.CONTROLLER_BUTTON_Y)) == inp.REFRESH
    assert i.translate(pygame.event.Event(pygame.JOYHATMOTION, value=(0, 1), hat=0)) == inp.UP


def test_unmapped_input_is_ignored():
    assert inp.Input().translate(key(pygame.K_q)) is None


def test_jobs_run_in_the_background_and_do_not_start_twice():
    jobs = Jobs()
    assert jobs.submit("slow", time.sleep, 0.2)
    assert not jobs.submit("slow", time.sleep, 0.2)
    assert jobs.running("slow")
    deadline = time.time() + 2
    results = []
    while not results and time.time() < deadline:
        results = jobs.drain()
        time.sleep(0.02)
    assert results[0].name == "slow" and results[0].ok
    assert not jobs.running("slow")


def test_job_errors_are_returned_not_raised():
    jobs = Jobs()

    def boom():
        raise ValueError("nope")

    jobs.submit("boom", boom)
    time.sleep(0.2)
    result = jobs.drain()[0]
    assert not result.ok and isinstance(result.error, ValueError)


def write_cli(tmp_path, body):
    cli = tmp_path / "batovpn"
    cli.write_text("#!/bin/bash\n" + body)
    cli.chmod(cli.stat().st_mode | stat.S_IEXEC)
    return str(cli)


def test_real_backend_parses_json(tmp_path):
    status = {"vpn": "on", "killswitch": {"enabled": True, "active": True}}
    cli = write_cli(tmp_path, f"echo '{json.dumps(status)}'\n")
    assert RealBackend(cli).status() == status


def test_real_backend_raises_with_exit_code_and_message(tmp_path):
    cli = write_cli(tmp_path, 'echo "batovpn: no network, connect Wi-Fi first" >&2; exit 3\n')
    with pytest.raises(BackendError) as err:
        RealBackend(cli).connect()
    assert err.value.code == BackendError.NO_NETWORK
    assert err.value.message == "no network, connect Wi-Fi first"


def test_real_backend_passes_arguments(tmp_path):
    cli = write_cli(tmp_path, 'echo "$@" > "$(dirname "$0")/args"\n')
    RealBackend(cli).set_killswitch(False)
    assert (tmp_path / "args").read_text().strip() == "killswitch off"
    RealBackend(cli).connect("gr-99.protonvpn.udp")
    assert (tmp_path / "args").read_text().strip() == "connect gr-99.protonvpn.udp"


def test_real_backend_uses_env_cli_path(monkeypatch):
    monkeypatch.setenv("BATOVPN_CLI", "/somewhere/batovpn")
    assert RealBackend().cli == "/somewhere/batovpn"
    assert os.environ["BATOVPN_CLI"] == "/somewhere/batovpn"


def test_real_backend_turns_a_hung_command_into_a_timeout(tmp_path):
    cli = write_cli(tmp_path, "sleep 5\n")
    with pytest.raises(BackendError) as err:
        RealBackend(cli, timeout=0.5).set_provider("generic")
    assert err.value.code == BackendError.TIMEOUT
    assert "took longer than 0.5 s" in err.value.message


def test_real_backend_sends_the_login_on_stdin_not_as_arguments(tmp_path):
    cli = write_cli(tmp_path, 'echo "$@" > "$(dirname "$0")/args"; cat > "$(dirname "$0")/stdin"\n')
    RealBackend(cli).set_login("proton", "me", "s3cret")
    assert (tmp_path / "args").read_text().strip() == "login proton"
    assert (tmp_path / "stdin").read_text() == "me\ns3cret\n"


def test_busy_exit_code_is_known(tmp_path):
    cli = write_cli(tmp_path, 'echo "batovpn: already connecting" >&2; exit 7\n')
    with pytest.raises(BackendError) as err:
        RealBackend(cli).connect()
    assert err.value.code == BackendError.BUSY
