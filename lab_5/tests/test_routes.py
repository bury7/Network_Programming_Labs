import pytest
from flask.testing import FlaskClient

from app import create_app


def test_create_app_applies_config() -> None:
    assert create_app({"TESTING": True}).config["TESTING"] is True
    assert create_app().config["TESTING"] is False


def test_index(client: FlaskClient) -> None:
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.get_json()["service"] == "Network tools API"
    assert "/health" in resp.get_json()["endpoints"]


def test_health(client: FlaskClient) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok"}


def test_subnet_ok(client: FlaskClient) -> None:
    resp = client.get("/api/subnet?cidr=192.168.1.0/24")
    assert resp.status_code == 200
    assert resp.get_json() == {
        "network": "192.168.1.0",
        "broadcast": "192.168.1.255",
        "netmask": "255.255.255.0",
        "prefix": 24,
        "addresses": 256,
        "hosts": 254,
        "first_host": "192.168.1.1",
        "last_host": "192.168.1.254",
    }


def test_subnet_host_bits_are_ignored(client: FlaskClient) -> None:
    data = client.get("/api/subnet?cidr=10.1.2.3/30").get_json()
    assert data["network"] == "10.1.2.0"
    assert data["hosts"] == 2


@pytest.mark.parametrize(
    ("cidr", "hosts", "first", "last"),
    [("10.0.0.0/31", 2, "10.0.0.0", "10.0.0.1"), ("10.0.0.5/32", 1, "10.0.0.5", "10.0.0.5")],
)
def test_subnet_tiny_networks(client: FlaskClient, cidr: str, hosts: int, first: str, last: str) -> None:
    data = client.get(f"/api/subnet?cidr={cidr}").get_json()
    assert data["hosts"] == hosts
    assert data["first_host"] == first
    assert data["last_host"] == last


@pytest.mark.parametrize("query", ["", "?cidr=", "?cidr=abc", "?cidr=192.168.1.0/33", "?cidr=::1/128"])
def test_subnet_bad_cidr(client: FlaskClient, query: str) -> None:
    resp = client.get(f"/api/subnet{query}")
    assert resp.status_code == 400
    assert "cidr" in resp.get_json()["error"]


@pytest.mark.parametrize(
    ("address", "version", "flags"),
    [
        ("192.168.0.1", 4, {"is_private": True, "is_global": False, "is_loopback": False, "is_multicast": False}),
        ("8.8.8.8", 4, {"is_private": False, "is_global": True, "is_loopback": False, "is_multicast": False}),
        ("127.0.0.1", 4, {"is_private": True, "is_loopback": True, "is_multicast": False}),
        ("224.0.0.1", 4, {"is_private": False, "is_loopback": False, "is_multicast": True}),
        ("::1", 6, {"is_private": True, "is_global": False, "is_loopback": True, "is_multicast": False}),
    ],
)
def test_ip_ok(client: FlaskClient, address: str, version: int, flags: dict[str, bool]) -> None:
    resp = client.get(f"/api/ip?address={address}")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["address"] == address
    assert data["version"] == version
    assert {name: data[name] for name in flags} == flags


@pytest.mark.parametrize("query", ["", "?address=", "?address=999.1.1.1", "?address=host.example"])
def test_ip_bad_address(client: FlaskClient, query: str) -> None:
    resp = client.get(f"/api/ip{query}")
    assert resp.status_code == 400
    assert "address" in resp.get_json()["error"]


def test_stats_no_values(client: FlaskClient) -> None:
    resp = client.get("/api/stats")
    assert resp.status_code == 400
    assert "error" in resp.get_json()


def test_stats_single_value(client: FlaskClient) -> None:
    data = client.get("/api/stats?v=5").get_json()
    assert data == {"count": 1, "mean": 5.0, "min": 5.0, "max": 5.0, "variance": 0.0}


def test_stats_several_values(client: FlaskClient) -> None:
    data = client.get("/api/stats?v=1&v=2&v=3&v=4").get_json()
    assert data["count"] == 4
    assert data["mean"] == 2.5
    assert data["min"] == 1.0
    assert data["max"] == 4.0
    assert data["variance"] == pytest.approx(5 / 3)


@pytest.mark.parametrize("query", ["v=nan", "v=inf", "v=1e308&v=1e308"])
def test_stats_rejects_non_finite_values(client: FlaskClient, query: str) -> None:
    resp = client.get(f"/api/stats?{query}")
    assert resp.status_code == 400
    assert resp.get_json() == {"error": "Values must be finite numbers"}
