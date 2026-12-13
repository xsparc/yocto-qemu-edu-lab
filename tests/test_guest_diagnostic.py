# SPDX-FileCopyrightText: 2026 Yocto QEMU EDU learning project contributors
# SPDX-License-Identifier: MIT
"""Execute the guest shell program against a temporary modeled sysfs device.

Only its fixed driver directory is relocated in the test copy. The packaged
command gains no alternate-root option. cat models driver readback, while real
shell redirection records writes. This is not a kernel or QEMU qualification.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "meta-qemu-edu/recipes-support/qemu-edu-tools/files/qemu-edu-test"
SHELL = shutil.which("sh")


@unittest.skipUnless(
    os.name == "posix" and SHELL, "requires a POSIX shell and symlinks"
)
class GuestDiagnosticTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory(prefix="edu-diagnostic-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.driver = self.root / "driver"
        self.driver.mkdir()
        self.device = self.root / "device"
        self.device.mkdir()
        (self.driver / "0000:00:04.0").symlink_to(self.device, target_is_directory=True)
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.model = self.root / "model"
        self.model.mkdir()
        source = SOURCE.read_text(encoding="utf-8")
        marker = "DRIVER_DIR=/sys/bus/pci/drivers/qemu_edu"
        self.assertEqual(source.count(marker), 1)
        self.script = self.root / "qemu-edu-test"
        self.script.write_text(
            source.replace(marker, f"DRIVER_DIR='{self.driver}'"), encoding="utf-8"
        )
        for attribute in ("liveness", "trigger_irq", "factorial", "dma_roundtrip"):
            (self.device / attribute).write_text("untouched\n", encoding="utf-8")
        values = {
            "identification": "0x010000ed",
            "interrupt_mode": "msi",
            "dma_mask_bits": "28",
            "dma_buffer_size": "4096",
            "liveness": "input=0x12345678 result=0xedcba987 expected=0xedcba987",
            "factorial": "5! = 120",
            "dma_roundtrip": "length=64 result=passed",
            "irq_count": "0\n1\n1\n2\n2\n4",
            "last_irq_status": "0x00000400\n0x00000001\n0x00000100",
        }
        for name, value in values.items():
            self.value(name, value)
        cat = self.bin / "cat"
        cat.write_text(
            """#!/bin/sh
set -eu
name=${1##*/}
if [ "$name" = "${FAIL_READ:-}" ]; then
    /bin/cat "$MODEL/$name"
    exit 1
fi
case "$name" in
  irq_count|last_irq_status)
    head -n 1 "$MODEL/$name"
    tail -n +2 "$MODEL/$name" > "$MODEL/next"
    mv "$MODEL/next" "$MODEL/$name"
    ;;
  *) /bin/cat "$MODEL/$name" ;;
esac
""",
            encoding="utf-8",
        )
        cat.chmod(0o755)
        lspci = self.bin / "lspci"
        lspci.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        lspci.chmod(0o755)

    def value(self, name: str, value: str) -> None:
        (self.model / name).write_text(value + "\n", encoding="utf-8")

    def run_guest(
        self, *args: str, fail_read: str = ""
    ) -> subprocess.CompletedProcess[str]:
        environment = {
            "PATH": f"{self.bin}:/usr/bin:/bin",
            "MODEL": str(self.model),
            "FAIL_READ": fail_read,
            "LC_ALL": "C",
        }
        return subprocess.run(
            [str(SHELL), str(self.script), *args],
            env=environment,
            text=True,
            capture_output=True,
            timeout=10,
            check=False,
        )

    def assert_failed(self, result: subprocess.CompletedProcess[str]) -> None:
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertNotIn("All EDU driver checks completed.", result.stdout)

    def test_success_checks_values_and_records_exact_writes(self) -> None:
        result = self.run_guest()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("All EDU driver checks completed.", result.stdout)
        for name, value in {
            "liveness": "0x12345678",
            "trigger_irq": "0x400",
            "factorial": "5",
            "dma_roundtrip": "64",
        }.items():
            self.assertEqual((self.device / name).read_text(), value + "\n")

    def test_last_complete_irq_window_succeeds(self) -> None:
        start = 2147483643
        self.value("irq_count", "\n".join(str(start + i) for i in (0, 1, 1, 2, 2, 4)))
        result = self.run_guest()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("interrupts after: 2147483647", result.stdout)

    def test_insufficient_or_ambiguous_budget_refuses_all_writes(self) -> None:
        for value in ("2147483644", "2147483647", "2147483648", "08", "-1", "0" * 80):
            with self.subTest(value=value):
                self.value("irq_count", value)
                self.assert_failed(self.run_guest())
                for name in ("liveness", "trigger_irq", "factorial", "dma_roundtrip"):
                    self.assertEqual((self.device / name).read_text(), "untouched\n")

    def test_foreign_interrupt_stops_before_next_operation(self) -> None:
        self.value("irq_count", "0\n1\n2\n3\n3\n5")
        self.assert_failed(self.run_guest())
        self.assertEqual((self.device / "factorial").read_text(), "untouched\n")
        self.value("irq_count", "0\n1\n1\n2\n4\n6")
        self.value("last_irq_status", "0x00000400\n0x00000001\n0x00000100")
        self.assert_failed(self.run_guest())
        self.assertEqual((self.device / "dma_roundtrip").read_text(), "untouched\n")

    def test_intx_is_an_admitted_resolved_mode(self) -> None:
        self.value("interrupt_mode", "intx")
        self.assertEqual(self.run_guest().returncode, 0)

    def test_wrong_liveness_stops_before_interrupt_writes(self) -> None:
        self.value("liveness", "input=0x12345678 result=0x00000000 expected=0xedcba987")
        self.assert_failed(self.run_guest())
        self.assertEqual((self.device / "trigger_irq").read_text(), "untouched\n")

    def test_wrong_factorial_stops_before_dma(self) -> None:
        self.value("factorial", "5! = 119")
        self.assert_failed(self.run_guest())
        self.assertEqual((self.device / "dma_roundtrip").read_text(), "untouched\n")

    def test_dma_failure_is_not_a_success(self) -> None:
        for value in (
            "length=64 result=timeout",
            "length=64 result=verify-failed",
            "length=64 result=faulted",
            "not-run",
        ):
            with self.subTest(value=value):
                self.value("irq_count", "0\n1\n1\n2\n2\n4")
                self.value("last_irq_status", "0x00000400\n0x00000001\n0x00000100")
                self.value("dma_roundtrip", value)
                self.assert_failed(self.run_guest())

    def test_missing_or_wrong_interrupt_completion_fails(self) -> None:
        for counts, status in (
            ("0\n0", "0x00000400"),
            ("0\n1", "0x00000000"),
            ("bad", "0x00000400"),
            ("2147483646", "0x00000400"),
            ("0\n1\n1\n2\n2\n3", "0x00000400\n0x00000001\n0x00000100"),
        ):
            with self.subTest(counts=counts, status=status):
                self.value("irq_count", counts)
                self.value("last_irq_status", status)
                self.assert_failed(self.run_guest())

    def test_identity_and_dma_contract_fail_before_writes(self) -> None:
        for name, value in (
            ("identification", "0x020000ed"),
            ("interrupt_mode", "auto"),
            ("dma_mask_bits", "32"),
            ("dma_buffer_size", "8192"),
        ):
            with self.subTest(name=name):
                previous = (self.model / name).read_text().strip()
                self.value(name, value)
                self.assert_failed(self.run_guest())
                self.assertEqual((self.device / "liveness").read_text(), "untouched\n")
                self.value(name, previous)

    def test_discovery_and_usage_fail_before_mutation(self) -> None:
        self.assertEqual(self.run_guest("unexpected").returncode, 2)
        (self.driver / "0000:00:05.0").symlink_to(self.device, target_is_directory=True)
        self.assert_failed(self.run_guest())
        (self.driver / "0000:00:05.0").unlink()
        (self.driver / "0000:00:04.0").unlink()
        self.assert_failed(self.run_guest())
        self.driver.rmdir()
        self.assert_failed(self.run_guest())
        self.assertEqual((self.device / "liveness").read_text(), "untouched\n")

    def test_failed_read_and_failed_write_do_not_report_success(self) -> None:
        for name in ("identification", "dma_mask_bits", "dma_buffer_size"):
            with self.subTest(name=name):
                self.assert_failed(self.run_guest(fail_read=name))
                self.assertEqual((self.device / "liveness").read_text(), "untouched\n")
        (self.device / "liveness").unlink()
        (self.device / "liveness").mkdir()
        self.assert_failed(self.run_guest())


if __name__ == "__main__":
    unittest.main()
