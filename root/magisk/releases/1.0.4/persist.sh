# Sourced by the worker and tests. Never assume a bus, port or disk number.
# A matching USB device must back a live Android adopted-storage mount.
read_volume() {
    VOLUME=
    [ -r "$STATE/persist-volume" ] && read -r VOLUME < "$STATE/persist-volume" || return 1
    case "$VOLUME" in
        *[!0-9a-fA-F-]*) return 1 ;;
        ????????-????-????-????-????????????) return 0 ;;
        *) return 1 ;;
    esac
}

adopted_disk() {
    local disk dm part
    disk=$1
    for dm in $(awk -v path="/mnt/expand/$VOLUME" '$4 == "/" && $5 == path {
        for (i=7; i<=NF; i++) if ($i=="-") {
            if ($(i+2) ~ /^\/dev\/block\/dm-[0-9]+$/) {
                name=$(i+2); sub(/^.*\//, "", name); print name
            }
            break
        }
    }' "$MOUNTINFO" 2>/dev/null); do
        for part in "$SYS/block/$dm"/slaves/sd*; do
            [ -d "$part" ] && [ "$part" -ef "$disk/${part##*/}" ] && return 0
        done
    done
    return 1
}

# A subshell pins the sysfs directory during discovery and write. If the
# device disappears, a new USB device on the same port cannot inherit a write.
enable_persist() (
    cd -P "$1" || exit 1
    matches_sandisk . || exit 1
    for disk in ./*:*/host*/target*/*/block/sd*; do
        [ -d "$disk" ] && adopted_disk "$disk" || continue
        target=$VOLUME
        read_volume && [ "$VOLUME" = "$target" ] || exit 1
        read -r value < power/persist || exit 2
        case "$value" in
            1) exit 0 ;;
            0) printf '1\n' > power/persist || exit 2 ;;
            *) exit 2 ;;
        esac
        read -r value < power/persist && [ "$value" = 1 ] && exit 0
        exit 2
    done
    exit 1
)

matches_sandisk() {
    local vid pid
    [ -r "$1/idVendor" ] && read -r vid < "$1/idVendor" && [ "$vid" = 0781 ] &&
        read -r pid < "$1/idProduct" && [ "$pid" = 5588 ]
}

check_persist() {
    local dev value
    read_volume || { RESULT=disabled; return 0; }
    RESULT=waiting
    for dev in "$SYS"/bus/usb/devices/*-*; do
        matches_sandisk "$dev" || continue
        if ! read -r value < "$dev/power/persist"; then
            RESULT=unavailable
            continue
        fi
        case "$value" in
            1) [ "$RESULT" != waiting ] || RESULT=enabled ;;
            0) enable_persist "$dev"
               case $? in
                   0) RESULT=applied ;;
                   1) [ "$RESULT" != waiting ] || RESULT=not_mounted ;;
                   *) RESULT=write_failed ;;
               esac ;;
            *) RESULT=unavailable ;;
        esac
    done
}
