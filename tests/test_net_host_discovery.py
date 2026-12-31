import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from net_host_discovery import expand_network, scan_hosts, write_csv  # noqa: E402


class ExpandNetworkTests(unittest.TestCase):
    def test_expand_slash30(self):
        self.assertEqual(expand_network("192.168.56.0/30"), ["192.168.56.1", "192.168.56.2"])

    def test_single_ip(self):
        self.assertEqual(expand_network("10.0.0.9"), ["10.0.0.9"])

    def test_public_refused_by_default(self):
        with self.assertRaises(ValueError):
            expand_network("8.8.8.0/30")

    def test_oversize_refused(self):
        with self.assertRaises(ValueError):
            expand_network("192.168.0.0/23")  # 510 hosts > 256 safety limit

    def test_invalid(self):
        with self.assertRaises(ValueError):
            expand_network("not-an-ip")


class ScanTests(unittest.TestCase):
    def test_scan_with_fake_prober_touches_no_network(self):
        alive = {"192.168.56.2"}
        found = scan_hosts(
            ["192.168.56.1", "192.168.56.2"],
            prober=lambda ip: ip in alive,
            resolver=lambda ip: "lab-host" if ip in alive else "",
        )
        self.assertEqual(found, [{"ip": "192.168.56.2", "hostname": "lab-host", "status": "up"}])

    def test_write_csv(self):
        rows = [{"ip": "192.168.56.2", "hostname": "lab-host", "status": "up"}]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "hosts.csv"
            write_csv(rows, path)
            with open(path, newline="", encoding="utf-8") as fh:
                self.assertEqual(list(csv.DictReader(fh)), rows)


if __name__ == "__main__":
    unittest.main()
