# Validation and limits

## Native path: observed on the TV

The original unmodified Google module was loaded manually with `insmod` returning 0. The kernel accepted it without changes to signature data, symbol CRCs, CFI, SELinux or other module checks. The module contains a signature trailer; acceptance alone does not prove that the TV trusted that signature.

The tested kernel configuration enabled module version checks, Clang CFI and full LTO. Original modules were extracted from the owner's local vendor boot image. Export CRCs were read offline from the matching boot image and cross-checked against 1,295 original-module imports. All 125 imports of the candidate driver matched: 123 kernel exports and two exports of the original loaded `mii` module.

The resulting Ethernet interface was bound to `/sys/bus/usb/drivers/r8152`, linked at 1000 Mb/s full duplex and was managed by Android EthernetTracker. Android reported Ethernet as its active default network. Routes to the LAN benchmark server used that interface and the corresponding interface counters increased by approximately 1.1 GB in each direction during the OpenSpeedTest session.

The completed browser test reported 590.8 Mb/s download, 713.6 Mb/s upload, 6 ms ping and 2 ms jitter. RX/TX error and dropped counters were zero after the test. The screenshot is included in this repository. This is a setup-specific, short LAN test; sustained operation, deep standby, firmware changes and reboot restoration remain unverified.

## Tools added by this repository

The public restore wrapper adds explicit checks around the same standard `insmod` operation. Its local hash validation, archive selection and early refusal guards have automated tests. Its read-only preflight can be used independently. End-to-end `--apply` of this exact public wrapper has not been run on the TV, and it should not be described as a separately tested installer.

No automatic-start Magisk module or one-click root/rootless switch is included.

## Rootless path

The rootless app is the 0.6.1 source snapshot from:

```text
https://github.com/johnfromul/Philips-OLED909-GLAN-RT8153
commit 8dd1673c994d8c9e16cfca12fb184bf7c544f1b8
```

Its native libraries, packet validation, localization and recovery history are documented in [the original validation notes](../rootless/docs/TESTING.md). Those tests predate the native module experiment. Different test clients and conditions prevent a controlled root-vs-rootless speed comparison.

Run the portable checks from the repository root:

```sh
python3 -m unittest discover -s root/tests -v
python3 rootless/build.py --test-only
```

These automated checks do not install anything on a TV or replace on-device network validation.
