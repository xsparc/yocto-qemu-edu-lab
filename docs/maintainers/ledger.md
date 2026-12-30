<!--
SPDX-FileCopyrightText: 2026 Yocto QEMU EDU learning project contributors
SPDX-License-Identifier: MIT
-->

# Delivery ledger

`tasks.toml` is authoritative. This view is kept compact for maintainers.

| ID | Milestone | Status | Outcome | Dependency | Next gate |
|---|---|---|---|---|---|
| A000 | M0 | Done | Project vision and trustworthy execution | - | Merged through pull request #1 |
| A001 | M1 | Done | Reproducible setup and fast validation | A000 | Merged through pull request #2 |
| A002 | M2 | Done | Automated QEMU guest verification | A001 | Merged through pull request #3 |
| A003 | M3 | Done | Observable MSI learning stage | A002 | Merged through pull request #4 |
| A007 | M3.1 | Done | Harden the host EDU DMA bounds | A003 | Squash-merged through pull request #5 as `083ddf5` |
| A004 | M4 | Done | Bounded EDU DMA support | A003, A007 | Documentation closeout squash-merged through pull request #8 as `01ff717` |
| A005 | M5 | Done | Portable ARM64 platform-driver lab | A004 | Squash-merged through pull request #9 as `e2d703e` |
| A006 | M6 | Done | Provider-neutral lab diagnostics | A005 | Squash-merged through pull request #11 as `b569199` |
| A008 | M7 | Done | SPDX 3 image-composition evidence | A006 | Squash-merged through pull request #12 as `00ad952` |
| A009 | M8 | Done | Isolated direct-eSDK application iteration | A008 | Squash-merged through pull request #14 as `4dd8c79` |
| A010 | M9 | Blocked | Source merged in PR17; live settings still differ from policy | A009 | Separately authorize the documented settings transaction or revise policy |
| A011 | M9.1 | Blocked | Assert actual PCI diagnostic readbacks and interrupt completion | A009 | Merged in PR19, awaiting independent review evidence |
| A012 | M9.2 | Blocked | Reversible ARM64 scratch exercise | A005 | Merged in PR20, awaiting independent review evidence |
| A013 | M9.3 | Blocked | Continuous PCI interrupt accounting | A009 | Merged in PR21, awaiting independent review evidence |
| A014 | M9.4 | Blocked | ARM64 IRQ mask and counter agreement | A005 | Merged in PR22, awaiting independent review evidence |
| A015 | M9.5 | In Progress | Walking-bit scratch exercise | A005 | Shell regressions and review |
