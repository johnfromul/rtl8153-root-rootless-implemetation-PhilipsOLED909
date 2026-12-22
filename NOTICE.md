# Component origins

## Rootless application

The `rootless/` source snapshot comes from the same owner's project:
https://github.com/johnfromul/Philips-OLED909-GLAN-RT8153

Snapshot commit: `8dd1673c994d8c9e16cfca12fb184bf7c544f1b8`.

The original Android SDK/NDK notices are retained under `rootless/licenses/`.
This repository does not add a new license grant to that existing application.

## Native kernel driver

The 1.0.2 and 1.0.2b native drivers use Google GKI build 13512086.
Its kernel source is available at:
https://android.googlesource.com/kernel/common/+/refs/tags/android14-5.15-2025-05_r1/

Magisk 1.0.3 and 1.0.4 use the unchanged driver from Google GKI build 16017554.
[Kernel source](https://android.googlesource.com/kernel/common/+/refs/tags/android14-5.15-2025-10_r5/) and [build, checksum and license details](root/magisk/releases/README.md#driver-provenance-and-license).

Linux kernel driver source is governed by its upstream GPL-2.0 terms and notices.
The driver binary, TV firmware and vendor boot modules are not committed to this
repository. Local downloads remain subject to their original component terms.

## Private recovery materials

Boot images, patched boot images, private signing keys, local BTF and raw logs are
kept in the owner's separate local recovery backup. They are not release assets
of this public repository.
