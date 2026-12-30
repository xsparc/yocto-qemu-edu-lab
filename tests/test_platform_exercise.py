# SPDX-License-Identifier: MIT
"""Exercise the real shell program against a relocated platform bus."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SOURCE = (
    Path(__file__).resolve().parents[1]
    / "meta-qemu-edu/recipes-support/qemu-edu-platform-tools/files/qemu-edu-platform-test"
)


@unittest.skipUnless(os.name == "posix", "requires a POSIX shell and symlinks")
class PlatformExercise(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.dev = self.root / "devices" / "edu"
        self.dev.mkdir(parents=True)
        driver = self.root / "qemu_edu_platform"
        driver.mkdir()
        (self.dev / "driver").symlink_to(driver)
        (self.dev / "identification").write_text("0x0100a64e\n")
        self.scratch = self.dev / "scratch"
        self.scratch.write_text("0xdeadbeef\n")
        self.shell = self.root / "guest"
        self.shell.write_text(
            SOURCE.read_text().replace(
                "/sys/bus/platform/devices", str(self.root / "devices")
            )
        )
        reader = self.root / "cat"
        reader.write_text("""#!/bin/sh
if [ "$1" = "$DEV/interrupt_count" ] && [ -f "$DEV/raise_irq" ]; then
    if [ "$FAULT" = race ]; then
        if [ -e "$DEV/polled" ]; then echo 5; else touch "$DEV/polled"; echo 4; fi
    else
        echo "$FAULT"
    fi
    exit 0
fi
if [ "$1" = "$DEV/scratch" ]; then
    value=$(/bin/cat "$1")
    echo "$value" >> "$DEV/observed"
    if [ -n "$FAULT" ] && [ "$value" = "$FAULT" ]; then echo 0x00000001; exit 0; fi
    if [ "$FAULT" = restore ] && [ "$value" = 0xdeadbeef ] && [ "$(wc -l < "$DEV/observed")" -gt 1 ]; then exit 1; fi
fi
exec /bin/cat "$1"
""")
        reader.chmod(0o755)

    def guest(self, *args: str, fault: str = "") -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["sh", str(self.shell), *args],
            check=False,
            env={
                "DEV": str(self.dev),
                "FAULT": fault,
                "PATH": f"{self.root}:/usr/bin:/bin",
            },
            text=True,
            capture_output=True,
            timeout=5,
        )

    def test_patterns_and_restore(self) -> None:
        result = self.guest("exercise")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            (self.dev / "observed").read_text().splitlines(),
            [
                "0xdeadbeef",
                "0x00000000",
                "0xffffffff",
                "0xaaaaaaaa",
                "0x55555555",
                "0xdeadbeef",
            ],
        )
        self.assertEqual(self.scratch.read_text(), "0xdeadbeef\n")

    def test_mismatch_restores_and_stops(self) -> None:
        result = self.guest("exercise", fault="0xaaaaaaaa")
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("0x55555555", (self.dev / "observed").read_text())
        self.assertEqual(self.scratch.read_text(), "0xdeadbeef\n")
        retry = self.guest("exercise")
        self.assertEqual(retry.returncode, 0, retry.stderr)
        self.assertEqual(self.scratch.read_text(), "0xdeadbeef\n")

    def test_restore_failure_never_reports_success(self) -> None:
        result = self.guest("exercise", fault="restore")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertIn("restore failed", result.stderr)

    def test_invalid_saved_value_is_untouched(self) -> None:
        for value in ("0x123", "0x0000000g", ""):
            self.scratch.write_text(value)
            self.assertNotEqual(self.guest("exercise").returncode, 0)
            self.assertEqual(self.scratch.read_text(), value)

    def test_bad_identity_and_extra_args_do_not_write(self) -> None:
        self.assertEqual(self.guest("exercise", "extra").returncode, 2)
        (self.dev / "identification").write_text("0x00000000")
        self.assertNotEqual(self.guest("exercise").returncode, 0)
        self.assertFalse((self.dev / "observed").exists())

    def test_failed_status_and_invalid_counter(self) -> None:
        (self.dev / "interrupt_count").write_text("3\n")
        result = self.guest("status")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        for count in ("invalid", "2147483647", "-1"):
            (self.dev / "interrupt_count").write_text(count)
            self.assertNotEqual(self.guest("raise", "1").returncode, 0)
            self.assertFalse((self.dev / "raise_irq").exists())

    def test_raise_verifies_requested_mask(self) -> None:
        (self.dev / "interrupt_count").write_text("3\n")
        target = self.dev / "raise_irq"
        for mask, status in (
            ("+10", "0x0000000a"),
            ("010", "0x00000008"),
            ("0xFFFFFFFF", "0xffffffff"),
        ):
            with self.subTest(mask=mask):
                target.unlink(missing_ok=True)
                (self.dev / "last_irq_status").write_text(status)
                result = self.guest("raise", mask, fault="4")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(target.read_text(), status + "\n")
                self.assertEqual(result.stdout, status + "\n")

    def test_raise_rejects_invalid_inputs_before_writing(self) -> None:
        (self.dev / "interrupt_count").write_text("3\n")
        for mask in ("0", "-1", "0x100000000", "1a", "08", "", "++1"):
            with self.subTest(mask=mask):
                self.assertEqual(self.guest("raise", mask).returncode, 2)
                self.assertFalse((self.dev / "raise_irq").exists())
        (self.dev / "identification").write_text("0x00000000")
        self.assertEqual(self.guest("raise", "1").returncode, 1)
        self.assertFalse((self.dev / "raise_irq").exists())

    def test_raise_rejects_interference_and_wrong_status(self) -> None:
        (self.dev / "interrupt_count").write_text("3\n")
        for fault in ("2", "5", "race", "invalid", "4"):
            with self.subTest(fault=fault):
                target = self.dev / "raise_irq"
                target.unlink(missing_ok=True)
                status = "0x00000002" if fault == "4" else "0x00000001"
                (self.dev / "last_irq_status").write_text(status)
                result = self.guest("raise", "1", fault=fault)
                self.assertTrue(target.exists())
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")

    def test_walk_every_bit_and_inverse_with_restoration(self) -> None:
        result = self.guest("walk")
        self.assertEqual(result.returncode, 0, result.stderr)
        expected = ["0xdeadbeef"]
        for index in range(32):
            mask = 2**index
            expected.extend([f"{mask:#010x}", f"{mask ^ 0xFFFFFFFF:#010x}"])
        expected.extend(["0xdeadbeef"])
        self.assertEqual((self.dev / "observed").read_text().splitlines(), expected)
        self.assertEqual(self.scratch.read_text(), "0xdeadbeef\n")

    def test_walk_high_bit_fault_restores_before_next_write(self) -> None:
        self.assertEqual(self.guest("walk", "extra").returncode, 2)
        self.assertFalse((self.dev / "observed").exists())
        result = self.guest("walk", fault="0x80000000")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("0x7fffffff", (self.dev / "observed").read_text())
        self.assertEqual(self.scratch.read_text(), "0xdeadbeef\n")
        self.assertNotEqual(self.guest("walk", fault="restore").returncode, 0)
