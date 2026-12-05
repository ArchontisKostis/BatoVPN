"""FakeBackend must answer with the same JSON keys as the batovpn command.

The TV app, its tests and (later) the Remote API's --fake mode all trust the
fake. If the CLI gains a field, this fails until the fake has it too.
"""

from common.fake_backend import FakeBackend


def keys(rows):
    return set().union(*(row.keys() for row in rows))


def test_status_keys_match(sandbox):
    sandbox.run("provider", "proton", check=True)
    sandbox.run("connect", check=True)
    assert set(FakeBackend(delay=0).status()) == set(sandbox.json("status", "--json"))


def test_providers_keys_match(sandbox):
    assert keys(FakeBackend(delay=0).providers()) == keys(sandbox.json("providers", "--json"))


def test_servers_keys_match(sandbox):
    sandbox.run("provider", "proton", check=True)
    assert keys(FakeBackend(delay=0).servers(ping=True)) == keys(sandbox.json("servers", "--json", "--ping"))


def test_checks_match(sandbox):
    fake = FakeBackend(delay=0).checks()
    real = sandbox.json("checks", "--json")
    assert [c["name"] for c in fake] == [c["name"] for c in real]
    assert keys(fake) == keys(real)
