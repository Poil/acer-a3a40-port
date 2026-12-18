#!/bin/sh
# fastboot-boot an image from stock Android and keep copying the kernel log of
# the new kernel to the host, so the last lines survive a power-off.
# Usage: boot-and-capture.sh <boot.img> <log prefix> [seconds]
set -u
img=$1 prefix=$2 secs=${3:-300}

adb reboot bootloader
for _ in $(seq 1 40); do fastboot devices | grep -q . && break; sleep 1; done
timeout 60 fastboot boot "$img" || exit 1

end=$(( $(date +%s) + secs ))
while [ "$(date +%s)" -lt "$end" ]; do
	if adb get-state 2>/dev/null | grep -q device; then
		# overwrite only with a non-empty snapshot
		adb shell dmesg > "$prefix.dmesg.tmp" 2>/dev/null &&
			[ -s "$prefix.dmesg.tmp" ] && mv "$prefix.dmesg.tmp" "$prefix.dmesg"
		adb shell dumpsys battery > "$prefix.battery.tmp" 2>/dev/null &&
			[ -s "$prefix.battery.tmp" ] && mv "$prefix.battery.tmp" "$prefix.battery"
		echo "$(date +%T) up $(grep -E 'level|USB powered|status' "$prefix.battery" 2>/dev/null | tr -s ' ' | tr '\n' ' ')"
	else
		echo "$(date +%T) no adb"
	fi
	sleep 2
done
