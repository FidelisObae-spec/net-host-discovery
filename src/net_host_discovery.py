#!/usr/bin/env python3
"""net-host-discovery: find live hosts on a lab / authorised network.

SAFETY: only scan networks you own or are explicitly authorised to test.
By default this tool refuses public IP ranges and networks larger than
MAX_HOSTS addresses. There is no internet-scanning default.

Example (your own lab network only):
    python3 src/net_host_discovery.py 192.168.56.0/24 --output discovered.csv
"""
from __future__ import annotations

import argparse
import csv
import ipaddress
import platform
import socket
import subprocess
import sys
from pathlib import Path

MAX_HOSTS = 256


def expand_network(target: str, *, allow_public: bool = False,
                   max_hosts: int = MAX_HOSTS) -> list[str]:
    """Expand a CIDR or single IP into a list of host addresses to probe.

    Raises ValueError for public ranges (unless allow_public) and for
    networks bigger than max_hosts (a deliberate safety guardrail).
    """
    try:
        network = ipaddress.ip_network(target.strip(), strict=False)
    except ValueError as exc:
        raise ValueError(f"invalid target {target!r}: {exc}") from exc
    if isinstance(network, ipaddress.IPv6Network):
        raise ValueError("IPv6 targets are not supported by this lab tool; use an IPv4 network")
    hosts = list(network.hosts()) if network.num_addresses > 1 else [network.network_address]
    if not network.is_private and not allow_public:
        raise ValueError(
            f"{target} is not a private network. Refusing by default — "
            "only scan networks you own or are authorised to test "
            "(pass --allow-public only for a network you are authorised to scan)"
        )
    if len(hosts) > max_hosts:
        raise ValueError(
            f"{target} has {len(hosts)} hosts, above the safety limit of {max_hosts}. "
            "Split it into smaller lab subnets (e.g. /24 or /25) instead."
        )
    return [str(h) for h in hosts]


def ping_probe(ip: str, timeout: float = 1.0) -> bool:
    """Real probe used by the CLI: one ping, True if the host replies."""
    system = platform.system().lower()
    if system == "windows":
        cmd = ["ping", "-n", "1", "-w", str(int(timeout * 1000)), ip]
    else:
        cmd = ["ping", "-c", "1", "-W", str(max(1, int(timeout))), ip]
    try:
        result = subprocess.run(cmd, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, timeout=timeout + 2)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0


def resolve_hostname(ip: str) -> str:
    try:
        return socket.gethostbyaddr(ip)[0]
    except (socket.herror, socket.gaierror, OSError):
        return ""


def scan_hosts(targets: list[str], prober=ping_probe, resolver=resolve_hostname) -> list[dict]:
    """Probe each target; return dicts for the hosts that reply.

    `prober` and `resolver` are injectable so tests (and offline demos)
    never touch a real network.
    """
    found = []
    for ip in targets:
        if prober(ip):
            found.append({"ip": ip, "hostname": resolver(ip), "status": "up"})
    return found


def write_csv(rows: list[dict], path) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["ip", "hostname", "status"])
        writer.writeheader()
        writer.writerows(rows)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Lab host discovery by ping. Only scan networks you own or are authorised to test.")
    parser.add_argument("target", help="IPv4 CIDR or single IP in your lab/authorised network, e.g. 192.168.56.0/24")
    parser.add_argument("--timeout", type=float, default=1.0, help="seconds to wait per host (default 1)")
    parser.add_argument("--output", help="also write found hosts to this CSV file")
    parser.add_argument("--allow-public", action="store_true",
                        help="allow a non-private target (only for networks you are authorised to scan)")
    args = parser.parse_args(argv)
    try:
        targets = expand_network(args.target, allow_public=args.allow_public)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"Scanning {len(targets)} address(es) in {args.target} (lab/authorised network only)...")
    found = scan_hosts(targets, prober=lambda ip: ping_probe(ip, args.timeout))
    for row in found:
        print(f"up  {row['ip']:<16} {row['hostname']}")
    print(f"{len(found)}/{len(targets)} host(s) up")
    if args.output:
        write_csv(found, Path(args.output))
        print(f"Wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
