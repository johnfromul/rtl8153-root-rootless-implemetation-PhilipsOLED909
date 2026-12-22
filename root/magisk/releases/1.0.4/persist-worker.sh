#!/system/bin/sh
# Called only by the validated Magisk late-start service.
MODDIR=${0%/*}
STATE=/data/adb/rtl8153-native
SYS=/sys
MOUNTINFO=/proc/1/mountinfo
umask 077
. "$MODDIR/persist.sh" || exit 1
exec 8>"$STATE/persist.lock"
/data/adb/magisk/busybox flock -n 8 || exit 0
echo "$$" > "$STATE/persist.pid"
trap 'rm -f "$STATE/persist.pid"' EXIT
last=
count=0
log="$STATE/persist.log"
[ ! -f "$log" ] || mv -f "$log" "$STATE/persist.previous.log"
while [ -d "$MODDIR" ] && [ ! -e "$MODDIR/disable" ] && [ ! -e "$MODDIR/remove" ]; do
    check_persist
    [ "$RESULT" != disabled ] || break
    if [ "$RESULT" != "$last" ] || [ "$RESULT" = applied ]; then
        if [ "$count" -ge 128 ]; then
            mv -f "$log" "$STATE/persist.previous.log"
            count=0
        fi
        read -r uptime rest < /proc/uptime
        echo "uptime=$uptime sandisk=$RESULT" >> "$log"
        count=$((count + 1))
        last=$RESULT
    fi
    # Ordinary sleep pauses during suspend. No wake lock or device reset.
    sleep 3
done
