# Native RTL8153 setup and recovery after a wipe

## Tested baseline

- Philips 65OLED909 / Android 14.
- Kernel **`5.15.180-android14-11-00042-g766efc243647-dirty`**, arm64.
- Existing Magisk root: `su -c id` reports `uid=0`.
- RTL8153 USB ID **`0bda:8153`**.
- Original `mii` kernel module already loaded.
- Unmodified Google GKI build **13512086**, source tag `android14-5.15-2025-05_r1`.

The module SHA-256 is:

```text
ef65d0d9d2d8ad70145ced02fa0b9cdbc9ad12468269c83633e9ccec8eaf9d3c
```

Matching only `5.15.180` does not establish compatibility. The provided loader requires the complete tested release string. CRC matching is additional evidence, not a substitute for kernel, configuration and runtime validation.

## 1. Restore access to the TV

After a wipe, reconnect Wi-Fi, enable Developer options and restore working Magisk root using the process appropriate to your exact firmware. Root installation and boot flashing are outside this implementation; a data wipe and a full firmware flash may affect root differently.

Keep the USB adapter connected, but initially disconnect its LAN cable. Stop the rootless app's VPN before loading `r8152`.

Enable both **regular USB debugging** and **Wireless debugging**. Pair the computer again if the wipe removed its trusted key:

```sh
adb pair TV_WIFI_IP:PAIRING_PORT
adb connect TV_WIFI_IP:CONNECT_PORT
adb -s TV_WIFI_IP:CONNECT_PORT shell su -c id
adb -s TV_WIFI_IP:CONNECT_PORT shell uname -r
```

Use the actual pairing and connection ports displayed by Android; they are different ports.

## 2. Keep ADB available when Ethernet takes over

Android's Wireless debugging toggle depends on a Wi-Fi connection. In the tested setup it turned off immediately after Wi-Fi was disconnected, and the ADB server stopped because regular debugging was disabled.

With regular USB debugging enabled, configure normal ADB TCP:

```sh
adb -s TV_WIFI_IP:CONNECT_PORT tcpip 5555
adb connect TV_WIFI_IP:5555
```

The following root setting was also used successfully on the tested TV:

```sh
adb -s TV_WIFI_IP:CONNECT_PORT shell 'su -c "settings put global adb_enabled 1"'
```

Changing the debug mode can restart `adbd` and interrupt the current connection. Reconnect on port 5555 afterward. Existing `ro.adb.secure=1` was retained; trusted host authorization was not disabled. Use a trusted LAN for the ADB listener and disable it when it is no longer needed.

## 3. Obtain and check the official driver

From the repository root:

```sh
python3 root/download_driver.py
```

This downloads the official archive to a temporary local file, reads only its exact `flatten/lib/modules/r8152.ko` entry and verifies the module's size and SHA-256. The resulting file is `root/modules/r8152.ko`, ignored by Git.

For offline recovery, retain that verified file in your own backup. A previously saved official archive can also be used:

```sh
python3 root/download_driver.py --archive /path/to/system_dlkm_staging_archive.tar.gz
```

## 4. Restore the native Ethernet path

```sh
python3 root/restore.py --target TV_WIFI_IP:5555 --check
python3 root/restore.py --target TV_WIFI_IP:5555 --apply
```

`--check` only reads the device state. `--apply` verifies the local module, transfers it to `/data/local/tmp/rtl8153-restore/`, verifies it again on the TV and invokes ordinary `insmod`. If `r8152` is already loaded, it leaves the current instance untouched. It does not force a load or alter module checks, SELinux, network addresses or firmware partitions.

The original TV loads `mii` from its own boot ramdisk. If it is missing, investigate the matching TV firmware and its original modules before continuing; the public tool stops instead of substituting an unrelated dependency.

Manual equivalent, after the same preflight checks:

```sh
adb -s TV_WIFI_IP:5555 shell mkdir -p /data/local/tmp/rtl8153-restore
adb -s TV_WIFI_IP:5555 push root/modules/r8152.ko /data/local/tmp/rtl8153-restore/r8152.ko
adb -s TV_WIFI_IP:5555 shell 'su -c "insmod /data/local/tmp/rtl8153-restore/r8152.ko"'
```

The standard load succeeded on the tested TV, registered `r8152-cfgselector` and `r8152`, selected USB configuration 1 and created `eth1`.

## 5. Connect and verify

Connect the LAN cable and select DHCP or static Ethernet settings in the TV's Android settings. Use an address appropriate to your own LAN, with a valid gateway and DNS. The tested static configuration was applied through Android, not by the loader.

```sh
adb connect TV_ETHERNET_IP:5555
adb -s TV_ETHERNET_IP:5555 shell 'su -c "ip -brief address; dumpsys ethernet"'
adb -s TV_ETHERNET_IP:5555 shell 'su -c "cat /sys/class/net/eth1/speed; cat /sys/class/net/eth1/duplex"'
adb -s TV_ETHERNET_IP:5555 shell 'su -c "readlink -f /sys/class/net/eth1/device/driver"'
```

Expected: a real USB-backed interface, speed `1000`, duplex `full`, driver `/sys/bus/usb/drivers/r8152`, and an EthernetNetworkAgent with IP, gateway and DNS. Use the interface name reported by the loader if Android assigns a name other than `eth1`.

## Reboots, updates and rollback

- This repository reproduces **manual loading into RAM**. The module does not automatically reload after a reboot. A wipe can remove its temporary file and IP configuration.
- For automatic loading, use the optional [Magisk module](PERSISTENT-ETHERNET.md). It supplements the manual loader above.
- A firmware/kernel update requires a new compatibility assessment; the loader intentionally stops on a different full kernel release.
- A normal reboot clears this temporary module load. Restore connectivity over Wi-Fi before retrying or switching to the rootless mode. No partition restoration is needed for the changes made by this loader.
- The optional `rtl_nic/rtl8153a-4.fw` patch was absent during the successful test and has not been installed by these tools.

## Driver source and origin

- [Official binary archive](https://ci.android.com/builds/submitted/13512086/kernel_aarch64/latest/raw/system_dlkm_staging_archive.tar.gz)
- [Exact kernel source tag](https://android.googlesource.com/kernel/common/+/refs/tags/android14-5.15-2025-05_r1/)
- [Driver source](https://android.googlesource.com/kernel/common/+/refs/tags/android14-5.15-2025-05_r1/drivers/net/usb/r8152.c)
- [Android GKI archive documentation](https://source.android.com/docs/core/architecture/kernel/gki-android14-5_15-deprecated-builds)
