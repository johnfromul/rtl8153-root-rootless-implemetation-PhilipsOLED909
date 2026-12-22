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

## Optional SanDisk USB Persist in 1.0.4

**Off by default.** The Ethernet driver and saved Wi-Fi fallback work without a flash drive. The extra worker starts only if the owner selects a volume locally. It supports the tested SanDisk USB ID `0781:5588` used as adopted storage on firmware 228.214. No fixed port, serial number, network address or owner volume UUID is shipped.

The TV switches off USB power in deep sleep. With [USB Persist](https://docs.kernel.org/driver-api/usb/persist.html), Linux can reset and verify a device while keeping the same mounted volume. This TV clears the flag during that reset. The worker checks every three seconds while Android is running, including after wake and delayed mounting. Before writing `1` it checks the USB ID and verifies that the disk partition backs the selected `/mnt/expand/<UUID>` mount through its device-mapper entry. It checks the value again after writing. It leaves Ethernet, hubs and unrelated drives alone. There is no forced reset, remount, wake lock or change to the kernel watchdog.

**Back up the volume before testing. Keep the same drive and hub connected throughout standby.** USB descriptor checks cannot reliably distinguish identical replacement drives. If the controller fails or the drive is removed, data may become inaccessible. This feature does not guarantee recovery from a hub timeout or kernel panic.

### Select one volume

After installing 1.0.4, open an interactive root shell on the TV with `adb shell`, then `su`. Run `sm list-volumes private` and identify the mounted SanDisk by its partition. For example, `private:8,18` corresponds to the partition listed in `/sys/dev/block/8:18`. Confirm that the USB parent reports `0781` and `5588` in `idVendor` and `idProduct`. If uncertain, leave enrollment disabled. Use the actual UUID from the last column of the selected mounted entry in the command below. Never use the internal volume marked `null`.

```sh
umask 077
mkdir -p /data/adb/rtl8153-native
chmod 700 /data/adb/rtl8153-native
echo 'REPLACE-WITH-THE-SELECTED-VOLUME-UUID' > /data/adb/rtl8153-native/persist-volume
chmod 600 /data/adb/rtl8153-native/persist-volume
```

Reboot once. Enrollment survives module updates and is removed by uninstalling 1.0.4. Reformatting changes the UUID and requires a new selection.

### Check the result and opt out

Run the status command above. Look for `PERSIST_CONFIGURED=1`, `PERSIST_WORKER=running` and `PERSIST=1` on the selected disk. Check again a few seconds after wake. The root-only `/data/adb/rtl8153-native/persist.log` records state changes with uptime. The log rotates after 128 records and retains one previous file. A new `sandisk=applied` indicates a verified write. A drive that has not mounted yet will be retried. A missing or invalid configuration keeps the worker off.

To stop automatic changes, remove only `/data/adb/rtl8153-native/persist-volume` in the root shell and reboot. The worker exits on its next check. Removing the file does not reset or detach the running disk. To revert the entire update, reinstall [1.0.3 for the same kernel](https://github.com/johnfromul/rtl8153-root-rootless-implemetation-PhilipsOLED909/releases/tag/magisk-v1.0.3) and reboot.

### On-device verification of 1.0.4

Tested on a Philips 65OLED909/12 running firmware 228.214 and Magisk 31.1 with the locally selected SanDisk attached through a GenesysLogic hub. The installed files matched the release ZIP. No manual driver load or USB Persist write was used during this test.

| Check | Observed result |
| --- | --- |
| Reboot from 1.0.3 | Magisk loaded the driver, enabled Wi-Fi and reported `STARTUP_OK=1`. Android selected validated Ethernet at 1000 Mb/s full duplex. |
| Delayed mount | At 27.16 s of uptime the volume was unavailable. The worker applied Persist at 33.29 s and confirmed it at 36.29 s. |
| Deep sleep | The kernel recorded 49.012 s asleep. The TV cut USB power and woke via the remote. The SanDisk reset in place and the kernel cleared its Persist flag. |
| Automatic recovery | The same worker applied Persist again at 162.79 s of uptime and confirmed it at 165.97 s. A separate read returned 1. The USB device number, mounted volume and mount ID were unchanged. |
| Post-wake checks | Ethernet was validated again at 1000 Mb/s full duplex. No SanDisk disconnect, failed cache flush, DPM timeout or new boot was recorded during this cycle. |

The controller still reported busy DMA pools. The test covers one reboot and one deep-sleep cycle with 1.0.4. It does not establish a fix for the intermittent USB hub kernel panic or long-term reliability. Wi-Fi failover was not exercised in this test.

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

Versions 1.0.2 and 1.0.2b use Google GKI build 13512086, source tag `android14-5.15-2025-05_r1`. Versions 1.0.3 and 1.0.4 use build 16017554, source tag `android14-5.15-2025-10_r5`. The release pages link to the GPL-2.0 sources and checksums.

Reboot and Wi-Fi fallback results for 1.0.2 are in [the validation report](VALIDATION.md#persistent-ethernet-and-wi-fi-fallback) and the [sanitized test summary](../verification/persistent-ethernet-results.json).
