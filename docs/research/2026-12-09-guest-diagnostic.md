<!-- SPDX-License-Identifier: MIT -->
# PCI guest diagnostic result assertions

Baseline `5e982a3cdc0637f71311218b27bcb146d60447fc`, reviewed 2026-12-09.
The account sweep authorizes a bounded advancement and Draft PR. The repository
has green Fast/metadata checks and completed driver/runtime milestones, but the
manual diagnostic prints its success banner after displaying values without
asserting their meaning. A wrong liveness or factorial result, or a DMA failure
readback, can therefore appear successful to a learner or shell caller.

Select repair of this real user path over a new board, transport adapter or
generic evidence report. Reuse the current PCI v3 contract and exact pinned
identity. The shell verifies fixed readbacks, mode and buffer bounds, and quiet
single-client completion counts/status. It rejects multi-device ambiguity before
writes. The packaged tool has no new path, environment or hardware selector.

The host regression fixture executes a copy of the actual shell source with
only the literal driver directory relocated. Temporary symlinks model device
discovery, a `cat` test double supplies driver readbacks and real shell
redirection records the four writes. MSI/INTx success, every result stage,
counter/status mismatch, counter exhaustion, ambiguous/absent devices, I/O
failure and command usage are covered. This proves the command's interpretation
and control flow; it does not simulate the kernel, MMIO, interrupt controller or
DMA implementation. Native POSIX execution is required and is reported skipped
on Windows, rather than emulated as hardware evidence.

No recipe, kernel, QEMU patch, source lock, manifest or evidence schema changes.
The existing OEQA smoke path continues to run the command when a full image is
built. New source checks do not relabel earlier image/runtime evidence. Rollback
is a focused revert of this command, regression suite and associated docs/state.

The stale A010 handoff was reconciled against merged PR17 and read-only live
settings. Merge/rebase remain enabled, automatic branch deletion disabled,
Actions allows all external actions and SHA pinning is not required. A010 is
blocked on a separately authorized settings transaction or policy revision;
none was performed. This source maintenance is independent of that gate.

Native workflow/evidence checks and the repository licensing map apply.
Independent review and full QEMU requalification remain explicitly separate
from hosted shell/static/metadata verification.

The [structured direction brief](2026-12-09-guest-diagnostic.json) records the
selected disposition and sources. The [QEMU EDU specification](https://www.qemu.org/docs/master/specs/edu.html)
describes the inversion, interrupt and bounded DMA learning interface. Exact
asserted strings and completion order come from this repository's tracked PCI
driver; current upstream documentation does not qualify a locked image.

Local verification ran 370 tests with 44 expected native-platform skips and
passed all native contract validators, shell syntax, ShellCheck 0.11.0,
actionlint 1.7.12, and lint/format/type checks for the new fixture. All four
schema oracles passed with locked package versions on Windows. Local REUSE
6.2.0 passed for all 140 tracked files with zero issues; the exact
Linux wheel-digest and container licensing lanes remain hosted checks. The
nine new POSIX tests are explicitly among the local skips. No actual guest
success is inferred from those skipped fixtures.
