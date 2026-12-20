# A3-A40 kernel bring-up log (2026-12-18)

Base: mt8163-dev/android_kernel_amazon_mt8163 `lineage-17.1` (Fire HD 8 douglas, 3.18.19), local branch `a3a40`
in `../tools/kernel`. Toolchain: LineageOS aarch64-linux-android-4.9. Build: `make O=out-a3a40 a3a40_defconfig && make O=out-a3a40 -j20` (~1 min).
Boot image: `scripts/mkboot_mtk.py` rebuilds the stock layout (v0 header, 512-byte MTK `KERNEL`/`ROOTFS` headers,
Image.gz + appended DTB, stock cmdline `bootopt=64S3,32N2,64N2`). Tested with `fastboot boot` only (RAM, nothing flashed).
Logs: stock Android `/proc/last_kmsg` after a *warm* reset (ram_console, 64 KB at 0x44400000) → `../logs/last_kmsg-vN.txt`.

| Image | Result | Root cause | Fix |
|---|---|---|---|
| v1–v3 | hang at 0.05 s, WDT reboot | `atag,devinfo`: Acer LK passes 50 words, Fire kernel expects 41 → reads data_size 0xffffffff → memory overwrite | `DEVINFO_MAX_SIZE 50` + clamp loop (`drivers/misc/mediatek/devinfo`) |
| (v1) | log cut early | ram_console DRAM size 2 MB vs 64 KB reserved by Acer DT | `CONFIG_MTK_RAM_CONSOLE_DRAM_SIZE=0x10000` |
| v4 | oops 0.42 s `stk3x1x_init` | Fire ALS/PS + BMA253 drivers, no such parts on A3-A40 | disable ALSPS/JSA1214, ACCELEROMETER/BMA253 |
| v5 | oops 0.43 s `idme_get_dev_flags_value` (from accdet) | Amazon IDME node absent with Acer LK | NULL checks in `drivers/misc/idme.c` |
| v6 | runs 209 s, init starts, no display update, no USB | `/system` not mounted: fstab `verify` needs dm-verity | `CONFIG_DM_VERITY=y` (+ `CONFIG_BACKLIGHT_SUPPORT_LP8557=y`) |
| v7 | oops 7.3 s `mtk_wcn_consys_hw_init` (wmt_loader) | Acer consys node has 2 reg entries (MCU, TOPCKGEN), Fire driver wants MCU, AP_RGU, TOPCKGEN | patched DTB `dt/a3a40.dtb`: AP_RGU 0x10007000 added at index 1 |
| v8 | runs, **kernel shows Acer logo** (display path OK), Android stuck, no USB | see v9 | |
| v9 (debug ramdisk: ro.secure=0, adb at `on init`) | still no USB at all | `android_usb: enable 0->0 case - no usb cable`: musb only connects when `mt_get_charger_type()` == STANDARD_HOST; charger type never detected | v10: `CONFIG_POWER_EXT` (debug only) |
| v10 | **USB enumerates** (0502:387b) but adb `unauthorized`: Acer user-build adbd ignores ro.adb.secure | | `/adb_keys` (host pubkey) in ramdisk |
| v11 | **adb shell under our kernel** (uid shell, no root). surfaceflinger aborts `no suitable EGLConfig` / mali `DDK ... none of the GPUs matched` | `/dev/mali0` missing: `13040000.gpu` not bound to `mali` driver (mfg probed OK, DT/clocks match). Probe error lost: dmesg starts at 9 s (LOG_BUF_SHIFT=17) | v12: `CONFIG_LOG_BUF_SHIFT=21` |
| v12 (LOG_BUF_SHIFT=21) | full dmesg: `mali: Unknown GPU ID 0`, `scpsys: Failed to power on domain mfg` | Acer DT scpsys `clocks = <clk26m, MM_SEL>`; Fire scpsys driver needs MFG_SEL as "mfg" clock | DT: scpsys `clocks = <0x6 0x46 0x6 0x43>` |
| v13 | GPU up (mali-renderer), panic `primary_display_free_fb_buf` memset | LK logo framebuffer 0xbc600000 (32 MB) is outside the kernel memory map; Fire code frees it via `__va` | only free when `pfn_valid` (`videox/primary_display.c`) |
| v14 | system_server runs, panic `mt65xx_led_set` → `i2c_smbus_read_byte_data(NULL)` | Acer DT `ti,lp8557-led` vs driver `ti,lp8557_led` → no client | add Acer compatible + NULL-safe I2C helpers (`leds/leds_drv.c`) |
| v15 | **Android UI shown** (cryptfs "enter password"), audio beeps | keystore: `UREE_RegisterSharedmem ioctl ENOTTY`: Acer libtz_uree uses ioctl 'T' nr 6 (48-byte param = shm param + tag) | `MTEE_CMD_SHM_REG_WITH_TAG` → `tz_client_reg_sharedmem` (tag ignored) |
| v16 | **Android 6 fully boots** on 3.18.19-a3a40: /data decrypted, `sys.boot_completed=1` | | |
| v17 | **touchscreen driver works** (fw 0x1015 / id 0x0fcc, events), but taps land in the wrong place | no Elan driver; vibr LDO off | new minimal driver `drivers/input/touchscreen/elan_a3a40.c` (no IAP/flash), DT `cap_touch@10` + `vtouch-supply = <vibr>` (2.8 V) |
| v18 | **touch validated by user** (nav buttons, touch indicator under finger) | v17 mapping was wrong: Android display is landscape by default (`SurfaceOrientation 1`), touch must be reported in panel portrait frame | defaults `swap_xy=0 invert_x=1` |
| v19 (a3a40_debug without POWER_EXT) | adb came up (USB detected), then power-off, black screen. Stock reported battery 2 % afterwards | charger driver never bound: Acer DT `ti,bq24296` vs driver `ti,bq24297` → `chargin_hw_init_done` false, no charger type. Power-off most likely the low-battery shutdown (battery drained during the POWER_EXT sessions) | bq24296 compatible + i2c id; retest at > 30 % with `scripts/boot-and-capture.sh` |
| v20 (no POWER_EXT) | **charging works**: BQ24296 bound, USB detected, status charging; SOC 7 % (stock 6 %), 3.88 V, 37 °C | v19 power-off: fuel gauge read 0 V / 0 °C because the Acer DT has no PMIC AUXADC channel numbers (stock kernel hardcoded them) → SOC 0 → low-battery shutdown | DT `bat_meter`: `vbat_channel_number=6` (ISENSE, power path) `isense=7` (BATSNS) `vbattemp=5` (BATON1) `vcharger=4` (VCDT) `swchr_power_path=1`, as on douglas/giza |
| v21 (+ `selinux_legacy_netlink=1`) | **accelerometer works** (rotation follows, user-validated); **Wi-Fi scans and connects** | no LIS3DH driver in the tree; Wi-Fi: SELinux denied `netlink_generic_socket` to wpa_supplicant (kernel always uses the 4.2+ netlink classes, stock Android 6 policy does not know them) | new `accelerometer/lis3dh` driver (MTK framework); opt-in `selinux_legacy_netlink=` boot option, only for the stock Android 6 tests (not needed on Android 10) |

## Status (v21)

Working: display, GPU, touch, audio card, USB/adb, /data decryption, charger + fuel gauge, accelerometer, Wi-Fi
(stock Android 6 userspace, with `selinux_legacy_netlink=1`).
Not working yet: cameras (0). Untested: Bluetooth, suspend/resume.
Tracked in the GitHub issues of this repo.

Other config: LCM `nt71397_wuxga_dsi_vdo_nt65902` (reconstructed driver), LCM 1920x1200, `CONFIG_ENABLE_BACKLIGHT_FACTOR` off
(Amazon-only symbols).

## Notes

- adbd cannot go root (Acer user build); debug access uses `/adb_keys` in the ramdisk (see `ramdisk-debug/`).
- Stock Mali kernel driver is r7p0-02rel0, the one built here (the tree also has r20p0, unused).

## LineageOS 17.1 (Android 10)

Installed with fastboot on 2026-12-18 (build `17.1-20261218-UNOFFICIAL-a3a40`, kernel `g70447850`).
Build and install steps: [build/README.md](../build/README.md).

| Step | Result | Cause | Fix |
|---|---|---|---|
| v23 kernel on stock Android 6 | charging stopped after ~20 min ("Battery ID disconnect") | Amazon multi battery profile reads a battery ID on AUXADC 1, wired differently here | `CONFIG_MTK_MULTI_BAT_PROFILE_SUPPORT` off (kernel 70447850) |
| Boot image without MTK headers | boots, but the panel stays on the boot logo | the Acer LK needs the KERNEL/ROOTFS headers for the display | device `mkbootimg.mk` adds them; the OTA zip still lacks them, install with fastboot |
| First LineageOS boot | boot animation forever, no USB | stock /data still encrypted; adb off by default | `fastboot erase userdata` + `formattable` /data; `persist.sys.usb.config=mtp,adb` + host key |
| Recovery | boot loop, LK hang or no menu | linker shims missing from the ramdisk; ramdisk over 4 MiB overwritten by ram_console | shims `.recovery`, stripped lzma -9 ramdisk, tags at 0x4e000000 (device f6e9be0) |
| Touch | inverted | LineageOS uses the panel in its 1920x1200 frame at rotation 0 | driver defaults swap_xy=1 invert_x=0 (the LK truncates the cmdline) |
| Bluetooth | "No Bluetooth Address", then crash in `parse_read_local_extended_features_response` | no Amazon idme; MTK controller quirk | address from the nvram BT_Addr record; mt8163-common patches applied |
| mediaserver | crash loop ("stack corruption detected") | camera blobs vs `-fstack-protector` | mt8163-common bionic patch |
| Microphone | recorder freezes on stop; audio HAL crashes (Blisrc_Process, then StreamIn::getCapturePosition) | MTK HAL resampler crash; legacy HAL has no get_capture_position | capture policy 48 kHz stereo only (device tree); hardware/interfaces patch 0003 (common fork) |
| Cameras: none found | every sensor power-on failed ("voltage_count = -22") | Fire power sequence powers a VCAMI2C supply this board lacks | `camera_project/a3a40`: stock Acer sequences, decoded from the stock kernel (kernel bad25d6e) |
| Cameras: touch dead after boot | Elan gets one interrupt, then nothing | OV5670/OV5675 drivers probe write id 0x20 = 7-bit 0x10, the touch controller on the same I2C bus | probe 0x6c only (kernel b1e04517) |
| Front camera missing | GC2365 never searched | the Fire `libcameracustom` knows only GC2355/OV5648/OV5670 | Acer `libcameracustom` (vendor fork ce09c32) |
| Front image upside down | 180 degrees | GC2365 driver header enabled H+V mirror | no mirror (kernel 9f7e24db) |
| Android 6 + our kernel | system_server restart loop (WifiScanningService NPE) | Fire Wi-Fi driver vs Acer Android 6 HAL | none needed: Android 6 only |

### Status (LineageOS 17.1)

Working: display, GPU (Mali r7p0), touch, audio playback, microphone, Wi-Fi, Bluetooth (scans devices),
accelerometer and auto-rotation, rear and front cameras, charging and fuel gauge, adb, /data (52 GB),
Google Play with MindTheGapps (optional build, `WITH_GAPPS=true`).
Cameras: rear OV5670 and front GC2365 (this unit; OV5675/GC2355 variants untested).
Recovery works (menu, adb). Untested: deep sleep / battery life.

### Recovery (working since 2026-12-19)

- `adb reboot recovery` boots Android: the kernel's RTC recovery flag is not the one the Acer LK reads.
  The LK does honour a `boot-recovery` command in the misc (`para`) partition, and refuses
  `fastboot oem reboot-recovery` ("not support on security").
- `fastboot boot` only takes the kernel from the downloaded image; the ramdisk comes from the boot
  partition. A recovery cannot be tested that way.
- Fixed so far: RD_LZMA in the kernel (LZMA recovery ramdisk), RECOVERY ramdisk header, six libraries
  missing from the recovery ramdisk (init could not link: "Attempted to kill init! exitcode=0x100").
- What finally made it boot (device f6e9be0, common 15bfc0f):
  - The common tree's `TARGET_LD_SHIM_LIBS` also applies in recovery: loading libc, liblog,
    libbase or libcutils pulls in `libshim_pthread/log/base/atomic.so`. None were in the
    recovery ramdisk, so every binary (init first) died with `CANNOT LINK EXECUTABLE`, and init
    exiting with code 1 made the kernel panic. Found by unpacking the ramdisk on the running
    tablet and running its binaries in a chroot (with /proc and /dev mounted).
  - The ramdisk must end before 0x44400000 (ram_console). Stripping the symbol tables bionic keeps
    in linker64 and libc, plus `lzma -9`, brings it from 4.4 to 4.0 MiB. The build fails if it is over.
  - Device tree (tags) at 0x4e000000 and ramdisk at 0x44000000, as in the stock recovery. Moving the
    ramdisk to 0x45000000 instead made the LK hang on the "will boot in 5 seconds" screen.
  - `ro.adb.nonblocking_ffs=0` in recovery too, or adb enumerates (18d1:d001) but stays offline.
- Bisection that pointed at the ramdisk rather than the kernel: the stock Acer recovery boots; our
  kernel with the stock recovery ramdisk and header boots too.
- With the ramdisk no longer overlapping ram_console, `/proc/last_kmsg` after a failed recovery boot
  shows its log. The `quiet` cmdline keeps the early boot within its 64 KiB.
- To enter recovery: write a `boot-recovery` BCB at the start of `para`. LineageOS recovery clears it
  on "Reboot system now".
- **Getting out of a boot loop** without buttons: run `sudo python3 scripts/pl_fastboot.py` while the
  device loops. It sends `FASTBOOT` to the preloader (reply `READYTOOBTSAF`), the LK starts in fastboot
  mode, then restore `para` from the backup (`fastboot flash para para.bin`).
- The Acer LK keeps only the first 100 characters of the boot image command line: parameters after
  that (the `elan_a3a40.*` ones, `buildvariant`) never reach the kernel. The touch axis mapping is now
  the driver default (swap_xy=1, invert_x=0).
- The LK refuses fastboot when the battery is low ("low power, need battery charging"), and then also
  ignores the preloader FASTBOOT handshake. Charge before testing.

### Charging

- The device tree has no `jeita_*_cv_voltage`: the JEITA CV was 0, the bq24297 clamped it to 3.5 V and
  a flat battery read as "Full" and never charged. The kernel now falls back to 4.2 V.
- Off-mode charging (KPOC), fixed in kernel 13abfec2. Powering off with a charger attached makes LK boot
  the kernel with boot mode 8 (`/sys/class/BOOT/BOOT/boot/boot_mode`). The battery meter probe appends
  `androidboot.mode=charger` to `saved_command_line`, but `/proc/cmdline` (what init reads) was copied
  earlier, at fs_initcall. So Android booted normally while the USB gadget stayed in its KPOC setup:
  MTP only, 0e8d:2008, `functions` stuck at `mtp`, no adb over USB.
  `fs/proc/cmdline.c` now takes its copy again at late_initcall_sync, and `mt_boot_common.c` appends the
  mode itself if nothing did. With the fix the charger animation stays on, and a long press on power
  boots Android with boot mode 0 and adb over USB.
- `adb reboot -p` is a reboot with the argument `-p`, not a power off. Use `adb shell reboot -p`.
- Wi-Fi sometimes stops after screen-off suspend: scans come back empty until Wi-Fi is toggled. Fixed, see below.

### Before publishing an image

- Build without `A3A40_ADB_KEYS` (no adb key baked in) and with adb disabled by default.
- `persist.adb.tcp.port` was set by hand on the development tablet only; it is in no image.

## Wi-Fi lost after sleep (2026-12-19)

On battery, after the screen had been off for a while, Wi-Fi was disconnected and every scan
came back empty (`wificond: Unexpected empty scan result!`) until Wi-Fi was toggled off and on.
On USB the tablet never suspends, so the bug only showed on battery.

Cause: Android never configures WoWLAN, and without a WoWLAN config cfg80211's `wiphy_suspend()`
calls `cfg80211_leave_all()`: every suspend disconnected the link
(`CTRL-EVENT-DISCONNECTED ... locally_generated=1` right after `PM: suspend entry`), and the
MediaTek firmware did not scan properly again after resume.

Fix (kernel 97d1411f): the driver gives its wiphy a default WoWLAN config (`any`), so the link
stays up across suspend and the driver's own suspend handling applies. Verified: 12 suspend
cycles on battery, no disconnection.

## Wi-Fi stuck after connecting, or finding no network after a disconnection (2026-12-20)

Two symptoms remained after the WoWLAN fix, both from the same trigger. Right after a connection,
wpa_supplicant sends ANQP (GAS) queries to the other APs of the network, which asks the driver to
remain on their channel (here channel 36, or the other 2.4 GHz AP on channel 1).

1. Scans failing with "device busy". If the AIS join timer fired during that remain-on-channel,
   `aisFsmRunEventJoinTimeout()` released the channel but never set `fgIsInfraChannelFinished`.
   Back in NORMAL_TR every scan request was then pended forever, cfg80211 kept its scan open and
   wificond got `NL80211_CMD_TRIGGER_SCAN failed: Device or resource busy` on every attempt.
   Seen on 2 boots out of 2. Fix (kernel 3bc57226): set the flag in every AIS state.

2. No network found after a disconnection. While connected, the firmware never grants another
   channel: the request is aborted ungranted (`ChReq net=0 ... c=36`, then `ChAbort` without
   `ChGrant`). From then on every scan sweeps for about 9 s instead of 0.6 s and passes no beacon
   or probe response to the host (the driver only re-reports its cache, with empty frames). It does
   not show while connected; after the next disconnection (AP restart, distance, suspend...) every
   scan comes back empty and Wi-Fi never reconnects until it is toggled, which reloads the firmware.
   In every log, each connection followed by an ungranted request was followed by a failed
   reconnection, and no other connection was.
   Fix (kernel d0dd62ea): `mtk_cfg80211_remain_on_channel()` returns -EBUSY when connected on another
   channel, so only the ANQP query fails. Verified: 6 runs of fresh connection, forced disconnection
   and 30 s screen off; the request was refused 7 times, no slow scan, reconnection in 1-2 s every
   time (before: no reconnection in 2 runs out of 2).

Dead ends: the firmware "system suspend" notification (`CMD_ID_SET_SYSTEM_SUSPEND`, sent whenever
the ARP filter cannot be set) looked suspicious, but removing it changed nothing in a control run.
The Wi-Fi firmware is the stock Acer `WIFI_RAM_CODE_8163`; newer builds exist (other MT8163
tablets) but were not needed.
