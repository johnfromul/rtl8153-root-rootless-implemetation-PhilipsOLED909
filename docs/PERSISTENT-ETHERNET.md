# Persistent RTL8153 Ethernet with Wi-Fi fallback

The packages below load the native `r8152.ko` driver and require Magisk root. The rootless app uses Android USB Host and `VpnService`.

The module ID is `rtl8153_native_ethernet`. See the [firmware and kernel compatibility table](../README.md#automatic-loading-after-reboot) for downloads and verification status.

After Android starts, the module loads the same unmodified, verified Google
`r8152.ko`. Android discovers the real USB Ethernet interface and normally
selects validated Ethernet ahead of Wi-Fi. Saved Wi-Fi remains enabled for
fallback. This TV can leave Wi-Fi unassociated while Ethernet is active;
it reconnects to the saved network when Ethernet disappears.

## Install or restore

Check the running kernel with `adb shell uname -r`. With existing Magisk root, select the matching release ZIP in Magisk and reboot. The CLI example below uses 1.0.2 for firmware 146.220. For another firmware, substitute the matching ZIP name in both commands.

```sh
adb push RTL8153-Native-Ethernet-1.0.2-Magisk.zip /data/local/tmp/
adb shell 'su -c "magisk --install-module /data/local/tmp/RTL8153-Native-Ethernet-1.0.2-Magisk.zip"'
adb reboot
```

Select the correct ADB device with `-s` if several are connected. Connect
the RTL8153 adapter and Ethernet cable. DHCP or the existing static
Ethernet settings are managed by Android. Store a working Wi-Fi network
in the TV settings before relying on fallback.

## Verify

```sh
adb shell 'su -c "cat /data/adb/rtl8153-native/startup.log"'
adb shell 'su -c "sh /data/adb/modules/rtl8153_native_ethernet/status.sh"'
```

Expected: `STARTUP_OK=1`, `R8152_LOADED=1`, a USB-backed Ethernet interface,
1000/full when linked, and Ethernet as the active default network.

The script has bounded waits, validates the full kernel release and the
driver SHA-256, and uses a process lock to avoid concurrent loads. It runs
in Magisk's late-start service stage. It does not force routes or network
scores. Android can select Wi-Fi if Ethernet disappears or fails validation.

The module does not install the optional RTL8153 firmware patch. SELinux
stays Enforcing and the normal kernel module checks remain in place.

## Disable or remove

Disable this module in Magisk and reboot. For ADB recovery:

```sh
adb shell 'su -c "touch /data/adb/modules/rtl8153_native_ethernet/disable"'
adb reboot
```

A data wipe removes Magisk modules and may erase network settings. Restore
Magisk root, install this ZIP again and configure saved Wi-Fi and Ethernet.
A different kernel requires new compatibility verification; the installer
refuses to load on another full kernel release.

Versions 1.0.2 and 1.0.2b use Google GKI build 13512086, source tag `android14-5.15-2025-05_r1`. Version 1.0.3 uses build 16017554, source tag `android14-5.15-2025-10_r5`. The release pages link to the GPL-2.0 sources and checksums.

Reboot and Wi-Fi fallback results for 1.0.2 are in [the validation report](VALIDATION.md#persistent-ethernet-and-wi-fi-fallback) and the [sanitized test summary](../verification/persistent-ethernet-results.json).
