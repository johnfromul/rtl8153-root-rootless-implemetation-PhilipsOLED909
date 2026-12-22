#!/system/bin/sh
MODDIR=${0%/*}
. "$MODDIR/common.sh"
echo "KERNEL=$(uname -r)"
echo "WIFI_ON=$(settings get global wifi_on)"
echo "BOOT_ID=$(cat /proc/sys/kernel/random/boot_id)"
if [ -d /sys/module/r8152 ]; then echo 'R8152_LOADED=1'; else echo 'R8152_LOADED=0'; fi
for n in /sys/class/net/*; do
    driver=$(readlink -f "$n/device/driver" 2>/dev/null || true)
    [ "$driver" = /sys/bus/usb/drivers/r8152 ] || continue
    echo "USB_ETHERNET=$(basename "$n")"
    for property in carrier speed duplex operstate; do
        printf '%s=' "$property"
        cat "$n/$property" 2>/dev/null || true
    done
done
ip -brief address
dumpsys connectivity | grep -E 'Active default network|NetworkAgentInfo.*Ethernet|NetworkAgentInfo.*WIFI'
STATE=/data/adb/rtl8153-native
if [ -r "$STATE/persist.pid" ] && read -r worker < "$STATE/persist.pid" &&
    grep -aq 'persist-worker.sh' "/proc/$worker/cmdline" 2>/dev/null; then
    echo "PERSIST_WORKER=running"
else
    echo "PERSIST_WORKER=stopped"
fi
. "$MODDIR/persist.sh"
if read_volume; then echo PERSIST_CONFIGURED=1; else echo PERSIST_CONFIGURED=0; fi
for dev in /sys/bus/usb/devices/*-*; do
    matches_sandisk "$dev" || continue
    echo "SANDISK=${dev##*/} PERSIST=$(cat "$dev/power/persist" 2>/dev/null || echo unavailable)"
done
[ ! -r "$STATE/persist.log" ] || tail -5 "$STATE/persist.log"
