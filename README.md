# RTL8153 on Philips OLED909: root and rootless implementations

Two tested approaches to USB Gigabit Ethernet on a **Philips 65OLED909 / Android 14**:

- **Root:** load a compatible, unmodified `r8152` kernel module and let Android manage a real USB Ethernet interface (`eth1` in the tested installation).
- **Rootless:** use the included Android app to bridge RTL8153 CDC ECM traffic through a local `VpnService` / TUN interface.

The supported chipset is **Realtek RTL8153**, USB ID **`0bda:8153`**.

## Choose an approach

| | Root / native Ethernet | Rootless / USB-to-VPN app |
|---|---|---|
| Root required | Existing Magisk / `su` | No |
| Data path | Android networking → `r8152` → USB Ethernet | Eligible IPv4 apps → local TUN → userspace ECM bridge → USB Ethernet |
| Real system `eth` interface | Yes | No |
| Android VPN slot | Available for other use | Occupied by this app |
| USB configuration in the tested setup | 1, selected by the kernel driver | 2, CDC ECM |
| Restoration after reboot | Optional Magisk module loads the driver and enables saved Wi-Fi fallback | [Always-on VPN and optional ADB Helper](#adb-helper-for-android-14) for USB access after reboot |
| Compatibility | Exact tested kernel and ABI | Android 8+, ARM/ARM64 and compatible CDC ECM adapter; tested on OLED909 |

Use one approach at a time. Disconnect the rootless VPN before loading the native driver. Switching back requires releasing the native driver and reconnecting the adapter in the appropriate configuration; automatic switching between modes has not been implemented.

## Native Ethernet results

Verified on **24 October 2026**:

- Kernel: `5.15.180-android14-11-00042-g766efc243647-dirty`.
- Magisk root, SELinux **Enforcing**.
- Unmodified Google GKI `r8152.ko`, build **13512086**.
- All **125 imported symbol CRCs matched** the tested TV: 123 kernel exports and two original `mii` exports.
- Standard `insmod` returned **0**; driver version **v1.12.13**.
- Actual USB-backed `eth1`, **1000 Mb/s full duplex**, USB connection **5000 Mb/s**.
- Android EthernetTracker created an EthernetNetworkAgent and applied IP, gateway and DNS configuration.
- ADB worked over the Ethernet address on port 5555.

OpenSpeedTest ran **in the TV browser against a local LAN server**, using the native Ethernet route:

| Metric | Result |
|---|---:|
| Download to TV | **590.8 Mb/s** |
| Upload from TV | **713.6 Mb/s** |
| Ping | **6 ms** |
| Jitter | **2 ms** |

![Completed native Ethernet test](docs/native-ethernet-speedtest.png)

These are end-to-end LAN measurements, not Internet speed or guaranteed adapter limits. No RX/TX errors or dropped packets were recorded after the test. Automatic restoration after a real reboot and Wi-Fi fallback after simulated USB interface removal were subsequently verified with Magisk module 1.0.2. Long-term stability remains unverified. The driver logged a missing optional `rtl_nic/rtl8153a-4.fw` patch; this benchmark was obtained without installing that patch.

## Root quick start

Start with an already rooted TV, the **exact kernel above**, a connected RTL8153 adapter and working ADB. Keep the LAN cable disconnected until regular ADB is enabled, so that Wi-Fi debugging remains available.

```sh
python3 root/download_driver.py
python3 root/restore.py --target TV_WIFI_IP:5555 --check
python3 root/restore.py --target TV_WIFI_IP:5555 --apply
```

The downloader obtains the module directly from the official Google archive and verifies its exact SHA-256. The restore tool checks root, the kernel, USB ID and regular ADB before loading anything. It refuses a different kernel. The original TV already has `mii` loaded; the public restore tool requires it rather than redistributing a vendor module.

Connect the LAN cable after loading the module, then configure DHCP or static Ethernet in Android. See **[Native Ethernet setup and wipe recovery](docs/ROOT-SETUP.md)** for ADB pairing, port 5555, verification and manual commands.

The manual restore script does not configure automatic startup. Its apply wrapper has not been exercised end to end on the TV; it reproduces the standard module-loading operation that was verified manually.

### Automatic loading after reboot

The packages below load the native `r8152.ko` driver and require Magisk root. The rootless app uses Android USB Host and `VpnService`.

| Magisk release | Philips firmware | Exact kernel | Verification |
| --- | --- | --- | --- |
| [1.0.2](https://github.com/johnfromul/rtl8153-root-rootless-implemetation-PhilipsOLED909/releases/tag/magisk-v1.0.2) | `TPM231WW_R.201.100.146.220` | `5.15.180-android14-11-00042-g766efc243647-dirty` | Ethernet, reboot and Wi-Fi fallback tested. |
| [1.0.2b](https://github.com/johnfromul/rtl8153-root-rootless-implemetation-PhilipsOLED909/releases/tag/magisk-v1.0.2b) | `TPM231WW_R.201.100.228.212` | `5.15.180-android14-11-00090-g9744df7c5889-dirty` | Driver ABI matched the firmware image. On-device testing is pending. |
| [1.0.3](https://github.com/johnfromul/rtl8153-root-rootless-implemetation-PhilipsOLED909/releases/tag/magisk-v1.0.3) | `TPM231WW_R.201.100.228.214` | `5.15.192-android14-11-00092-g9a68f81c71fb-dirty` | Manual loading and Ethernet tested. Automatic loading after reboot is pending. |
| [1.0.4](https://github.com/johnfromul/rtl8153-root-rootless-implemetation-PhilipsOLED909/releases/tag/magisk-v1.0.4) | `TPM231WW_R.201.100.228.214` | `5.15.192-android14-11-00092-g9a68f81c71fb-dirty` | Optional [USB Persist for a selected SanDisk volume](docs/PERSISTENT-ETHERNET.md#optional-sandisk-usb-persist-in-104). [Automatic startup and deep-sleep recovery verified](docs/PERSISTENT-ETHERNET.md#on-device-verification-of-104). |

Version 1.0.4 keeps the Ethernet driver from 1.0.3. Storage handling is off by default. Only a locally selected Android adopted volume on a SanDisk `0781:5588` qualifies.

Check the full kernel with `adb shell uname -r` and install the ZIP for that exact kernel. The local commands `python3 root/download_driver.py` and `python3 root/magisk/build.py` build **1.0.2 for 146.220**. See [Persistent Ethernet and Wi-Fi fallback](docs/PERSISTENT-ETHERNET.md) for installation and recovery.

## Rootless app

The `rootless/` directory contains the source for **0.6.4**, including ARMv7/ARM64 native code and Czech, English, German, Spanish and French resources.

**Rootless v0.6.4 (build 28)** restores USB Ethernet in the background on Android TV. Select **Connect Ethernet** once, then leave the app with Home. If Android drops USB access during standby, approve the USB request to resume with existing VPN consent. **Disconnect** turns automatic recovery off. [USB recovery settings](rootless/docs/SETUP.md#usb-recovery-on-android-tv-064-build-28)

The app supports automatic failover when **RTL8153 is primary**. In **IP settings**, enable **Built-in Ethernet backup**, **Wi-Fi backup**, or both. The app closes the USB tunnel when the USB connection fails and a selected backup is available. It restores the tunnel after verifying connectivity over RTL8153. [OLED909 test results](rootless/docs/TESTING.md#rtl8153-primary-with-built-in-ethernet-or-wi-fi-backup)

- [App overview and setup](rootless/README.md)
- [Build instructions](rootless/BUILDING.md)
- [Firmware 228.214 test results](rootless/docs/TESTING.md#root-free-v061-on-firmware-228214--verified-6-november-2026)
- [Recovery and permissions](rootless/docs/SETUP.md)
- [Signed APK v0.6.4](https://github.com/johnfromul/rtl8153-root-rootless-implemetation-PhilipsOLED909/releases/tag/v0.6.4)

```sh
cd rootless
python3 build.py --test-only
```

The app uses a **local** VPN interface; it does not send traffic to a remote VPN provider. Its current bridge is IPv4-only and does not implement multicast forwarding. It requires Android USB and VPN permission. Reboot recovery also depends on retained USB access and the system's always-on VPN setting, with lockdown disabled. Existing rootless measurements used different clients and are not a controlled head-to-head comparison with the native benchmark above.

### ADB Helper for Android 14

If the TV asks for USB access again after every reboot, use the optional [**RTL8153 USB ADB Helper ZIP**](https://github.com/johnfromul/rtl8153-root-rootless-implemetation-PhilipsOLED909/releases/download/v0.6.4/RTL8153-USB-ADB-Android14.zip) with the official **v0.6.4** APK. No root or APK update is required. Extract the ZIP on your computer. The helper runs once through ADB.

**Full reboot verified on a Philips 77OLED849/12** running Android 14 and firmware `TPM231WW_R.201.100.228.214`. With persistent USB access and Always-on VPN, a community tester reported no USB prompt and an active VPN after reboot. **Deep standby is still awaiting confirmation.** [Test scope](rootless/docs/TESTING.md#adb-helper-on-android-14)

1. Use the owner profile (Android user 0) and connect one RTL8153 (`0bda:8153`, CDC ECM). Select **Connect Ethernet** once, approve USB and VPN access, and return with **Home**. Leave **Let Android launch the app on USB attach** off. Enable [Always-on VPN](rootless/docs/SETUP.md#android-always-on-vpn) with **Block connections without VPN** off.
2. Open a terminal in the extracted folder. Check that `adb devices` shows only the intended TV. Run the compatibility check below. It verifies the APK signer, finds the app UID and checks that the TV allows USB management from ADB. **Stop if any command fails.**

```sh
adb push rtl8153-usb.jar /data/local/tmp/rtl8153-usb.jar
adb shell chmod 400 /data/local/tmp/rtl8153-usb.jar
adb shell "CLASSPATH=/data/local/tmp/rtl8153-usb.jar app_process /system/bin RtlUsb check"
```

3. After `Read-only check complete`, run the next command only if you want Android to remember access for this app UID and matching adapter. Removing the helper preserves this decision. The helper also supports a persistent denial, with no reset to “ask each time”.

```sh
adb shell "CLASSPATH=/data/local/tmp/rtl8153-usb.jar app_process /system/bin RtlUsb grant"
```

4. Verify the grant and remove the temporary JAR from the TV.

```sh
adb shell "dumpsys usb | grep -A 16 device_persistent_permissions | grep -E 'device_persistent_permissions|vendor_id=|product_id=|uid=|is_granted='"
adb shell rm -f /data/local/tmp/rtl8153-usb.jar
```

Look for `vendor_id=3034`, `product_id=33107`, the UID printed in step 2 and `is_granted=true` in the same persistent entry. A new app UID or different adapter may require another grant. The helper leaves VPN settings unchanged. [Full instructions, source code and block option](rootless/adb-helper/README.md)

## Layout

| Path | Contents |
|---|---|
| `root/` | Official-driver downloader, guarded native restore scripts and tests |
| `root/magisk/` | Persistent native Ethernet module builder, guard tests and [published package sources](root/magisk/releases/README.md) |
| `rootless/` | Android 0.6.4 app sources and portable build/test tools |
| `docs/ROOT-SETUP.md` | Native setup, wipe recovery and ADB troubleshooting |
| `docs/VALIDATION.md` | What was tested and what remains unverified |
| `verification/` | Public ABI and benchmark summary without private network logs |
| `NOTICE.md` | Component origins and retained third-party notices |

Private firmware backups, boot images, BTF files, device identifiers, signing keys and raw device logs are not published. The native module is downloaded locally rather than committed to Git.

This is an independent project, unaffiliated with Philips, TP Vision, Realtek or Google.
