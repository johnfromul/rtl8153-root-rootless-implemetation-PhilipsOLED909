# Validation

## Rootless v0.6.4 (build 28) on OLED909

The signed release APK was installed on the Philips 65OLED909/12 running Android 14, firmware `TPM231WW_R.201.100.228.214`, kernel `5.15.192-android14-11-00092-g9a68f81c71fb-dirty`. The test TV has Magisk. The native r8152 module was unloaded and disabled for the rootless tests. The app ran with normal Android USB and VPN consent, with no persistent USB grant. The RTL8153 used CDC ECM configuration 2. Wi-Fi remained available for ADB.

| Test | Result |
|---|---|
| Attach before selecting Connect Ethernet | The TV stayed on Home. Android did not offer to launch diagnostics. |
| Connect once, then return Home | DHCP, TUN, DNS and HTTPS 204 succeeded. |
| Unplug and reinsert USB during standby, then wake | Android asked for USB access once. Approving it restored the tunnel from Home without pressing Connect. DNS and HTTPS 204 passed. |
| Reboot with Always-on VPN off | The boot receiver started the service. Android had reset VPN authorization, so the app waited for consent. Manual USB and VPN approval restored connectivity. |
| Reboot with Always-on VPN on and lockdown off | The service started automatically. After one USB approval, the route returned to tun0 without opening the app. DNS and 3/3 pings passed. The first HTTPS check timed out. Check internet returned HTTP 204 on retry without reconnecting. |
| Short standby with USB access retained | The same tunnel remained active. No prompt appeared and 3/3 pings passed after waking. |
| Manual Disconnect, restore Magisk and reboot | The native driver loaded at 1000 Mb/s full duplex. The rootless service stayed off, Android showed no USB dialog, and 3/3 pings passed over eth1. |

The USB replug reproduced permission loss during sleep. An overnight standby cycle and other TV firmware versions still need field testing. See [setup and recovery](SETUP.md) for the Android settings used.

## ADB Helper on Android 14

Both TVs ran firmware `TPM231WW_R.201.100.228.214` with the signed v0.6.4 app. The [optional helper](../adb-helper/README.md) used the standard ADB shell (UID 2000) without `su`.

| Device | Test and result |
|---|---|
| Philips 77OLED849/12, unrooted, community report | The tester verified the persistent grant for the app UID and RTL8153. With Always-on VPN enabled, a full reboot finished without a USB prompt and the VPN was active. No separate post-reboot traffic measurement was reported. |
| Philips 65OLED909/12, Magisk installed | The USB service recorded the persistent grant and retained it after removal of the helper. The native driver remained active during this permission check. The earlier rootless reboot test above used ordinary temporary USB access. |

**Pending** — recovery after actual deep standby with persistent USB permission. The earlier short standby and USB replug tests used temporary access.

## Original v0.6.1 test setup

- Philips **65OLED909/12**, Android 14.
- Philips firmware **`TPM231WW_R.201.100.146.220`**, read from `ro.odm.tpvision.product.swver`.
- Kernel `5.15.180-android14-11-00042-g766efc243647-dirty`.
- RTL8153 USB Ethernet adapters, including an i-tec USB 3.0 adapter reported working by the user.
- App version **0.6.1**, version code **21**.

The kernel release above was read from the running TV with `uname -r`. These values describe the tested installation; they are not claims about the newest available firmware. Other firmware/kernel combinations have not been verified.

No firmware modification or root access was used.

## Automated checks

- Ten descriptor/device-filter checks.
- DHCP discovery/OFFER validation, packet bounds and 342 truncation cases.
- Static IPv4 validation, subnet routing, ARP and DHCP ACK parsing/truncation cases.
- Translation key parity and formatting-placeholder consistency for 187 resources in five language sets.
- Language-independent connection-state checks.
- APK alignment, signature validation, matching original release certificate and ZIP integrity.

The portable build script was tested on macOS with the verified release native libraries. The original native libraries were built with the NDK; the full cross-platform NDK path in the public build script has not been exercised on every supported build host.

## On-device language checks for 0.6.1

**1,683 compiled-resource comparisons passed with zero failures**:

- `cs-CZ`, `en-US`, `de-DE`, `es-ES`, `fr-FR`.
- `es-MX` and `fr-CA` regional fallback.
- `it-IT` to English fallback.
- `it-IT,fr-FR` to the supported French preference.

Main screens were visually checked in all five languages. App-only locale overrides were removed after testing; the app was left following the OS locale. Connection status updated correctly, and the USB connection remained available.

## Recovery checks introduced in 0.6.0

| Scenario | Result |
|---|---|
| Real reboot with connection enabled | Automatic service start, USB reconnection, DNS and HTTPS 204 |
| Synthetic process crash without system always-on | `START_STICKY` alone did not recover in that test |
| Synthetic process crash with system always-on | New process, automatic connection, DNS and HTTPS 204 |
| Short standby/wake | Sleep state confirmed; USB ADB connection worked after waking |
| Physical USB unplug/replug after about 15 seconds | Old session released, waiting state, automatic reconnection and HTTPS 204 |
| Manual Disconnect followed by real reboot | No active forwarding service and no TUN connection |
| Update to 0.6.1 | Automatic reconnection with settings retained and HTTPS 204 |

The native ARMv7 and ARM64 libraries are unchanged between 0.5.6, 0.6.0 and 0.6.1.

Long deep standby, prolonged DHCP renewal and all possible firmware-specific lifecycle conditions are not covered by these short tests. Recovery may also need persistent USB permission and system always-on configuration; see [SETUP.md](SETUP.md).

## Performance observations

An early optimized native version reached approximately 469 Mb/s download and 584 Mb/s upload in a short HTTP LAN test. Later 0.5.6 measurements in Kodi reached approximately 393 Mb/s LAN download with four connections and 484 Mb/s upload. The user subsequently reported an internet download of approximately 320 Mb/s with another RTL8153 adapter.

These observations used different test clients and conditions and are **not** controlled adapter comparisons or guaranteed limits. Version 0.6.1 adds localization; it has not been given a new independent throughput benchmark. Its native transfer libraries are unchanged.

The TV's internal RJ45 path measured approximately 93–94 Mb/s both with automatic negotiation and after manually selecting 1 Gb/s on the switch. Firmware/device-tree analysis selected the internal PHY path; no simple `force-100m` switch limiting an otherwise confirmed gigabit PHY was found. This is context for using USB Ethernet, not a claim that the app modifies the built-in port.

Raw private network captures, local addresses, device identifiers and screenshots are not included in the public repository.


## Root-free v0.6.1 on firmware 228.214 — verified 6 November 2026

The v0.6.1 userspace USB/ECM + VPN approach also worked on Philips 65OLED909/12 with firmware **`TPM231WW_R.201.100.228.214`** and kernel **`5.15.192-android14-11-00092-g9a68f81c71fb-dirty`**. The app needs ordinary Android USB and VPN consent, with no root permission granted to the app and no loaded `r8152` kernel module during the successful test.

After physically unplugging and reconnecting the USB adapter, DHCP assigned an address, the VPN tunnel was established, DNS over the VPN succeeded, and the app's HTTPS connectivity check returned **HTTP 204**. This confirms functional connectivity, not maximum speed, long-term stability or automatic recovery after reboot.

**When switching from the native Magisk driver:** stop using the native driver, unplug the adapter from the TV's USB port for at least 10 seconds, then reconnect it before starting the root-free app. Disconnecting only the Ethernet cable is insufficient. In our test, switching directly from `r8152` left the adapter unable to receive ECM traffic; a software USB reset did not fix it, but removing USB power did. If using only the root-free app, installing Magisk or obtaining root is not part of its setup. Removing an already loaded native driver was a privileged test-preparation step.

Test precision: the successful test used a locally rebuilt diagnostic version of the v0.6.1 sources with added Java USB transfer logging and the original release's unchanged native libraries. It was not a separate successful run of the byte-identical published APK. The evidence supports compatibility of the v0.6.1 implementation; the original release APK itself was not re-tested after the physical unplug/replug. The diagnostic APK was removed after testing. The previous kernel 5.15.180 / firmware 146.220 remains the original release's directly tested configuration.

## RTL8153 primary with built-in Ethernet or Wi-Fi backup

Tested with Android build **25** on a Philips 65OLED909/12 running Android 14, firmware `TPM231WW_R.201.100.228.214`, and an RTL8153 (`0bda:8153`) in CDC ECM mode. Fast native transfer was enabled and VPN lockdown was off.

| Setup | Result after unplugging just the cable from the RTL8153 |
|---|---|
| Built-in Ethernet selected as the sole backup, with both Ethernet cables connected at the start | The USB tunnel closed and traffic resumed over the built-in 100 Mb/s Ethernet port (`eth0`) without pressing **Disconnect**. |
| Both backups selected, with the built-in Ethernet disconnected and Wi-Fi available | The USB tunnel closed and traffic resumed over Wi-Fi (`wlan0`) without pressing **Disconnect**. |

In both cases, the app verified USB internet reachability after the cable was reconnected, reestablished the tunnel automatically, and passed its DNS and HTTPS checks. The two backup types were verified separately. Android's choice with both backup networks simultaneously validated, an upstream-only outage, and recovery after a TV reboot were outside this test.
