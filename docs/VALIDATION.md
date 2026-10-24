# Validation and limits

## Native path: observed on the TV

The original unmodified Google module was loaded manually with `insmod` returning 0. The kernel accepted it without changes to signature data, symbol CRCs, CFI, SELinux or other module checks. The module contains a signature trailer; acceptance alone does not prove that the TV trusted that signature.

The tested kernel configuration enabled module version checks, Clang CFI and full LTO. Original modules were extracted from the owner's local vendor boot image. Export CRCs were read offline from the matching boot image and cross-checked against 1,295 original-module imports. All 125 imports of the candidate driver matched: 123 kernel exports and two exports of the original loaded `mii` module.

The resulting Ethernet interface was bound to `/sys/bus/usb/drivers/r8152`, linked at 1000 Mb/s full duplex and was managed by Android EthernetTracker. Android reported Ethernet as its active default network. Routes to the LAN benchmark server used that interface and the corresponding interface counters increased by approximately 1.1 GB in each direction during the OpenSpeedTest session.

The completed browser test reported 590.8 Mb/s download, 713.6 Mb/s upload, 6 ms ping and 2 ms jitter. RX/TX error and dropped counters were zero after the test. The screenshot is included in this repository. This is a setup-specific, short LAN test; sustained operation, deep standby and firmware changes remain unverified. Reboot restoration was verified separately below.

## Tools added by this repository

The public restore wrapper adds explicit checks around the same standard `insmod` operation. Its local hash validation, archive selection and early refusal guards have automated tests. Its read-only preflight can be used independently. End-to-end `--apply` of this exact public wrapper has not been run on the TV, and it should not be described as a separately tested installer.

An optional automatic-start Magisk module is included; see the persistent Ethernet validation below. A one-click root/rootless switch is not included.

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
python3 -m unittest discover -s root/magisk/tests -v
python3 rootless/build.py --test-only
```

These automated checks do not install anything on a TV or replace on-device network validation.

## Persistent Ethernet and Wi-Fi fallback

Magisk module **1.0.2** was installed on the same TV and tested on 2026-10-24.
A real reboot produced a new boot ID; the startup service loaded `r8152.ko`
automatically and reported `WIFI_ON=1` and `STARTUP_OK=1`. The route to the
LAN server used `eth1`, linked at 1000 Mb/s full duplex. SELinux stayed Enforcing.
The startup address snapshot precedes link establishment; check the live status
script or ConnectivityService for the settled network state.

A detached, bounded diagnostic then unbound only the RTL8153 USB interface.
Android selected validated Wi-Fi, and an interface-bound ping to the LAN server
succeeded about 1.42 seconds after the test began. After the interface was
rebound, Android selected validated Ethernet again and an Ethernet-bound ping
succeeded about 3.73 seconds later. Both success markers were recorded.
This was software interface removal/reappearance, not a physical cable-pull test.

Android manages priority and routes; the module loads the verified driver and
enables saved Wi-Fi. Wi-Fi may be unassociated while Ethernet is active and
reconnect when needed. Existing TCP connections may need reconnecting when the
source IP changes. No continuous monitor, route overrides or network-score edits
are used. Long-duration operation, deep standby and firmware changes are untested.

See [installation and recovery](PERSISTENT-ETHERNET.md) and the
[sanitized test summary](../verification/persistent-ethernet-results.json).
Raw device logs and identifiers remain in the owner's private local backup.
