# net-host-discovery

**Lab host discovery scanner — Python, standard library only**

Finds which hosts are alive on a small network by pinging each address once and (optionally) resolving its hostname, then prints the results and can save them to CSV. A practical first networking-automation tool for a home/lab range.

> **Safety — read this first**
> - Only run this against networks **you own or are explicitly authorised to test** (your lab, your home network, a class lab with permission).
> - By default it **refuses public (non-private) IP ranges**.
> - By default it **refuses networks larger than 256 hosts** — split big ranges into lab subnets.
> - There is **no internet-scanning default** and no port scanning: one ICMP ping per address.
> - Scanning networks without permission can be illegal or against policy. When in doubt, don't scan.

## Run

```bash
python3 src/net_host_discovery.py 192.168.56.0/24 --output discovered.csv
```

Replace `192.168.56.0/24` with the private range of **your** lab network. Output lists each live host, a final `N hosts up` count, and writes a CSV with `ip,hostname,status` columns when `--output` is given. Exit code is `2` if the target is refused (public range, oversize, or invalid).

### Arguments

| Flag | Meaning |
| --- | --- |
| `target` | IPv4 CIDR or single IP (private/lab networks only, by default) |
| `--timeout SECONDS` | Wait per host (default `1`) |
| `--output FILE` | Also save found hosts to a CSV file |
| `--allow-public` | Allow a non-private target — only for a network you are authorised to scan |

## Test

Standard library only — no dependencies, and the tests never touch a real network (the probe function is injected):

```bash
python3 -m unittest discover -s tests -v
```

The tests cover range expansion, the public-range and oversize refusals, and CSV writing with a fake prober.

## How it works

1. Expand the target with `ipaddress` (host addresses only), apply the private-range and 256-host guardrails.
2. Ping each address once (`ping -c 1`, or `-n 1` on Windows).
3. For hosts that reply, try a reverse-DNS lookup; failures simply leave the hostname blank.
4. Print the live hosts and optionally write them to CSV for your records/CMDB notes.

## Limitations

- IPv4, ping-based, sequential: fine for a /24 lab, not a large estate — and the size limit is deliberate.
- A host that blocks ICMP will look down even if it is up. That is a known ping-scan limitation, documented rather than hidden.
- `samples/lab-network.txt` is a synthetic example range, not a scan result. No real network was scanned to make this repo.

## License

MIT — see `LICENSE`.
