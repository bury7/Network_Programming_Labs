import ipaddress
import math

from flask import Blueprint, Response, jsonify, request

bp = Blueprint("main", __name__)


@bp.get("/")
def index() -> Response:
    return jsonify(
        service="Network tools API",
        endpoints=["/health", "/api/subnet?cidr=<network>", "/api/ip?address=<ip>"],
    )


@bp.get("/health")
def health() -> Response:
    return jsonify(status="ok")


@bp.get("/api/subnet")
def subnet() -> tuple[Response, int] | Response:
    cidr = request.args.get("cidr", "")
    try:
        network = ipaddress.IPv4Network(cidr, strict=False)
    except ValueError:
        return jsonify(error="Parameter cidr must be an IPv4 network like 192.168.1.0/24"), 400
    total = network.num_addresses
    if total > 2:  # noqa: PLR2004
        first, last, hosts = network[1], network[-2], total - 2
    else:
        # /31 and /32 have no separate network and broadcast addresses
        first, last, hosts = network[0], network[-1], total
    return jsonify(
        network=str(network.network_address),
        broadcast=str(network.broadcast_address),
        netmask=str(network.netmask),
        prefix=network.prefixlen,
        addresses=total,
        hosts=hosts,
        first_host=str(first),
        last_host=str(last),
    )


@bp.get("/api/ip")
def ip_info() -> tuple[Response, int] | Response:
    address = request.args.get("address", "")
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return jsonify(error="Parameter address must be an IPv4 or IPv6 address"), 400
    return jsonify(
        address=str(ip),
        version=ip.version,
        is_private=ip.is_private,
        is_global=ip.is_global,
        is_loopback=ip.is_loopback,
        is_multicast=ip.is_multicast,
    )


@bp.get("/api/stats")
def stats() -> tuple[Response, int] | Response:
    values = request.args.getlist("v", type=float)
    if not values:
        return jsonify(error="No values"), 400
    mean = sum(values) / len(values)
    var = sum((x - mean) ** 2 for x in values) / (len(values) - 1) if len(values) > 1 else 0.0
    # NaN and Infinity are not valid JSON, so such input or overflow is rejected.
    if not all(math.isfinite(x) for x in (*values, mean, var)):
        return jsonify(error="Values must be finite numbers"), 400
    return jsonify(count=len(values), mean=mean, min=min(values), max=max(values), variance=var)
