#!/system/bin/sh
# Manual runtime load only. No persistent startup or system partition changes.
set -eu
EXPECTED_KERNEL='5.15.180-android14-11-00042-g766efc243647-dirty'
EXPECTED_SHA='ef65d0d9d2d8ad70145ced02fa0b9cdbc9ad12468269c83633e9ccec8eaf9d3c'
MODULE='/data/local/tmp/rtl8153-restore/r8152.ko'

[ "$(id -u)" = 0 ] || { echo 'ERROR: Existing Magisk/su root is required.'; exit 10; }
[ "$(uname -r)" = "$EXPECTED_KERNEL" ] || { echo 'ERROR: Kernel does not match the verified complete release string.'; exit 11; }
[ "$(settings get global adb_enabled)" = 1 ] || { echo 'ERROR: Enable regular USB debugging before the Ethernet transition.'; exit 12; }
[ "$(getprop service.adb.tcp.port)" = 5555 ] || { echo 'ERROR: Configure regular ADB TCP port 5555 first.'; exit 13; }
[ -d /sys/module/mii ] || { echo 'ERROR: Original mii dependency is not loaded.'; exit 14; }
found=0
for d in /sys/bus/usb/devices/*; do
    [ -f "$d/idVendor" ] && [ -f "$d/idProduct" ] || continue
    if [ "$(cat "$d/idVendor")" = 0bda ] && [ "$(cat "$d/idProduct")" = 8153 ]; then
        found=1
        echo "USB_ADAPTER=$d"
    fi
done
[ "$found" = 1 ] || { echo 'ERROR: USB adapter 0bda:8153 is not connected.'; exit 15; }
if [ "${1:---check}" = --check ]; then
    echo 'CHECK_OK: root, kernel, ADB, mii and USB adapter match.'
    ip -brief address
    exit 0
fi
[ "${1:-}" = --apply ] || { echo 'ERROR: Use --check or --apply.'; exit 16; }
[ "$(sha256sum "$MODULE" | cut -d ' ' -f 1)" = "$EXPECTED_SHA" ] || { echo 'ERROR: Driver SHA-256 mismatch.'; exit 17; }
if [ ! -d /sys/module/r8152 ]; then
    insmod "$MODULE"
else
    echo 'r8152 already loaded; keeping the current instance unchanged.'
fi
[ -d /sys/module/r8152 ] || { echo 'ERROR: r8152 did not load.'; exit 18; }
for n in /sys/class/net/*; do
    driver=$(readlink -f "$n/device/driver" 2>/dev/null || true)
    [ "$driver" = /sys/bus/usb/drivers/r8152 ] || continue
    echo "REAL_USB_ETHERNET=$(basename "$n")"
    for property in operstate carrier speed duplex; do
        printf '%s=' "$property"
        cat "$n/$property" 2>/dev/null || true
    done
done
ip -brief address
echo 'Driver loaded. Android manages IP configuration; configure Ethernet in the TV settings.'
