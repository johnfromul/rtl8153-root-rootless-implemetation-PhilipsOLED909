# Philips OLED909 GLAN RT8153

**Root-free USB Gigabit Ethernet for Android TV using a Realtek RTL8153 adapter.**

This app was developed and tested on a **Philips 65OLED909 running Android 14**. It provides an alternative USB Ethernet path when the TV firmware does not include a working RTL8153 kernel driver. Despite the requested repository name `RT8153`, the supported chipset is **RTL8153**.

**[Download the latest release](https://github.com/johnfromul/rtl8153-root-rootless-implemetation-PhilipsOLED909/releases/tag/v0.6.4)** · [Build instructions](BUILDING.md) · [Setup and recovery](docs/SETUP.md) · [Testing](docs/TESTING.md)

## How it works

```text
Android applications ↔ Android VpnService / TUN ↔ userspace ECM bridge ↔ RTL8153 USB adapter ↔ Ethernet
```

The app uses Android's USB Host API to access the adapter and creates a local IPv4 connection through `VpnService`. The native C++ data path uses asynchronous USB requests. It does **not** install a kernel driver, modify the TV firmware, require root, or send traffic to a remote VPN provider. The local VPN interface itself does not encrypt Ethernet traffic.

## Features

- RTL8153 CDC ECM device support for USB ID **`0bda:8153`**.
- ARMv7 and ARM64 native libraries; Android 8.0 / API 26 or newer.
- Automatic DHCP or manual IPv4 configuration, including gateway and DNS.
- Local ARP handling, address-conflict checks and DHCP lease renewal.
- Three native transfer threads, 256 asynchronous USB RX requests and 128 TX buffers.
- Foreground service with saved connection intent, reconnect attempts, boot recovery and USB reattach handling.
- **Czech, English, German, Spanish and French**, selected from Android's language configuration. English is the fallback.
- USB diagnostics, connection status, DNS/HTTPS checks and exportable logs.
- A yellow focus outline for remote-control navigation on the main screen and in settings.

## Quick start

1. Download and install the signed APK from [v0.6.4](https://github.com/johnfromul/rtl8153-root-rootless-implemetation-PhilipsOLED909/releases/tag/v0.6.4).
2. Connect a compatible RTL8153 adapter and an Ethernet cable.
3. Open the app.
4. Open **IP settings** and select DHCP or enter a valid manual configuration. Keep **Fast native transfer** enabled.
5. Select **Connect Ethernet**, approve USB and VPN access if requested, then select **Check internet**.

The connection uses one Android VPN slot and routes eligible IPv4 traffic through USB Ethernet. To keep Wi-Fi connected to the same LAN without the bridge's Ethernet address being claimed over Wi-Fi, enable **Fast native transfer** and use an APK with the updated native library. For a source build, use [`build.py --ndk`](BUILDING.md#full-source-build). The bridge gives the TUN interface a separate IPv4 address (normally `10.111.0.2`) and translates packets between that address and the Ethernet address. A log entry such as `TUN 10.111.0.2 ⇄ LAN 192.168.1.30` confirms that translation is enabled.

The published v0.6.1 APK, builds using `--native-apk` with that release, and the Java path (**Fast native transfer** off) retain the original behavior. With any of those, avoid keeping Wi-Fi and the USB Ethernet bridge on the same LAN. Android may also require an active underlying network for apps to use the VPN. If disconnecting Wi-Fi causes apps to report no network, use the updated native build with Wi-Fi connected.

For reliable unattended recovery, see [Setup and recovery](docs/SETUP.md). A boot receiver alone cannot restore a USB permission that Android has discarded.

## Backup when RTL8153 is primary

Open **IP settings**, select **USB Ethernet primary**, and check either or both backup options. The diagram in the settings previews which path is primary, where traffic goes during an outage, and when it returns.

| Backup option | When the app releases the USB tunnel |
|---|---|
| Built-in Ethernet backup | Android reports a validated wired system connection. |
| Wi-Fi backup | Android reports a validated Wi-Fi connection. |
| Both checked | Either of those networks is validated. |

The app checks connectivity through the USB tunnel. After repeated failures, it closes the tunnel and Android uses its system default network. If both backups are available, Android chooses the route. Before returning to USB, the app verifies an internet reply through the RTL8153 itself. Keep **Fast native transfer** enabled and Android’s **Block connections without VPN** off. See the [setup guide](docs/SETUP.md#connection-priority-and-tun-address) and [OLED909 test results](docs/TESTING.md#rtl8153-primary-with-built-in-ethernet-or-wi-fi-backup).

## Tested TV software

| Component | Configuration tested with the v0.6.3 changes |
|---|---|
| TV | Philips 65OLED909/12 |
| Operating system | Android 14 |
| Philips firmware | `TPM231WW_R.201.100.228.214` |
| Linux kernel | `5.15.192-android14-11-00092-g9a68f81c71fb-dirty` |

On this TV, USB Ethernet primary passed DHCP, DNS and HTTPS with Wi-Fi active and a manual TUN address. In Wi-Fi primary mode, turning Wi-Fi off brought up the USB backup on an automatically selected TUN address. DHCP, DNS and HTTPS passed with Wi-Fi off, and the USB tunnel closed after Wi-Fi returned. See [connection priority and TUN settings](docs/SETUP.md#connection-priority-and-tun-address). For earlier builds and firmware, see [testing details](docs/TESTING.md).

## Compatibility and limits

- Hardware tests used a Philips 65OLED909. A community tester also verified [reboot recovery with the ADB Helper](docs/TESTING.md#adb-helper-on-android-14) on a Philips 77OLED849/12.
- The adapter must expose a compatible **CDC ECM** configuration. Matching the marketing name or chipset family is not enough.
- RTL8156, RTL8157 and ASIX adapters are not supported by this release.
- IPv4 only. IPv6 is blocked while the local VPN is active. Multicast forwarding is not implemented.
- This is not a system Ethernet driver: it does not turn the USB adapter into a native Android `eth` interface.
- Other VPN apps cannot use the same VPN slot simultaneously.
- Gigabit Ethernet capability does not guarantee gigabit application throughput. USB hardware, CPU load, TUN overhead and the server affect performance.
- Android **Force stop** is respected. The app cannot guarantee recovery against every vendor-specific power-management policy.

The tested internal TV Ethernet path delivered approximately **94 Mb/s**. USB results were substantially higher; one user-reported internet test reached approximately **320 Mb/s**. These are setup-specific observations, not a throughput guarantee. See [testing details](docs/TESTING.md).

## Automatic recovery

The **v0.6.4 release (build 28)** keeps the diagnostics screen closed when Android TV detects the adapter. If USB access expires, the service requests permission once per attachment while the TV is awake. Approving the request resumes the connection automatically when VPN consent is still valid. See [USB recovery settings](docs/SETUP.md#usb-recovery-on-android-tv-064-build-28).

When you select **Connect Ethernet**, the app saves the requested connected state. It attempts to reconnect after boot, service recreation or USB reattachment. **Disconnect** disables that saved request, including across a reboot.

On the OLED909 **without a persistent USB grant**, enabling **Always-on VPN** let the service resume after reboot with a single USB approval. Without Always-on VPN, Android required VPN consent again. See the [build 28 results](docs/TESTING.md#rootless-v064-build-28-on-oled909).

### Optional ADB Helper for Android 14

On supported TVs, the [ADB Helper ZIP](https://github.com/johnfromul/rtl8153-root-rootless-implemetation-PhilipsOLED909/releases/download/v0.6.4/RTL8153-USB-ADB-Android14.zip) lets Android remember USB access for the signed v0.6.4 app and matching adapter without root. Extract the ZIP on your computer, [check compatibility and grant access](adb-helper/README.md), then verify the entry. Configure [Always-on VPN](docs/SETUP.md#android-always-on-vpn) separately with lockdown disabled.

**Full reboot verified.** A community tester using both settings on an unrooted Philips 77OLED849/12 (firmware 228.214) reported an active VPN with no USB prompt after reboot. **Deep standby remains unverified.**

## Repository layout

| Path | Contents |
|---|---|
| `src/` | Java UI, USB control, network configuration and recovery service |
| `native/ecmfast.cpp` | Asynchronous USB/TUN C++ data path |
| `res/` | Android resources and five language sets |
| `AndroidManifest.xml` | App components, permissions and version |
| `build.py` | Portable JDK / Android SDK / NDK build script |
| `tests/` | Java packet tests, resource checks and on-device locale checker |
| `docs/` | English setup and validation documentation |
| `licenses/` | Retained Android SDK/NDK third-party notices |

The release APK is signed with the original project development certificate. The private signing key is **not** published. A locally generated signing key will not produce an in-place update of the official APK.

## Reporting problems

Include the TV model, Android version, adapter USB VID/PID, app version and relevant error messages. Review exported logs before sharing them: they can contain local IP addresses, device paths and hardware information. Do not attach private signing keys or credentials.

This is an independent project and is not affiliated with Philips, TP Vision, Realtek or i-tec.
