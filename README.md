# Acer Iconia Tab 10 A3-A40 port

Bring-up of a newer Linux/Android stack on the Acer Iconia Tab 10 A3-A40
(MediaTek MT8163, codename `acer_jetfirefhd`, stock Android 6.0, kernel 3.18.22).

The kernel is the Fire HD 8 2016 (`douglas`) LineageOS 17.1 kernel, adapted to the Acer board:
[Poil/android_kernel_amazon_mt8163, branch `a3a40`](https://github.com/Poil/android_kernel_amazon_mt8163/tree/a3a40).

**Download:** [LineageOS 17.1 (Android 10), 2026-12-20](https://github.com/Poil/acer-a3a40-port/releases/tag/lineage-17.1-20261220):
install steps, working features and known issues are in the release notes.

LineageOS 17.1 works: display, touch, rotation, Wi-Fi (also across sleep), Bluetooth, audio,
microphone, cameras, charging (also off-mode) and LineageOS recovery.
The boot-by-boot history is in [docs/BRINGUP.md](docs/BRINGUP.md).

## Layout

| Path | Content |
|---|---|
| `docs/REPORT.md` | Hardware analysis of the A3-A40 (SoC, panel, touch, PMIC, partitions) |
| `docs/BRINGUP.md` | Boot-by-boot log: each failure, its root cause and the fix |
| `dt/acer-stock.dts` | Device tree appended to the stock Acer kernel (decompiled) |
| `dt/a3a40.dts` | The same DT with the fixes needed by the douglas kernel (consys, scpsys MFG clock, touch supply) |
| `reference/` | Panel driver reconstructed from the stock kernel |
| `scripts/` | Boot image unpack/repack (MTK headers) and disassembly helpers |
| `ramdisk-debug/` | Patch to the stock ramdisk for root-less early adb while bringing the kernel up |

## Build and test

```sh
export ARCH=arm64 CROSS_COMPILE=<aarch64-linux-android-4.9>/bin/aarch64-linux-android-
make O=out a3a40_defconfig && make O=out -j$(nproc)
pydtc pack dt/a3a40.dts -o a3a40.dtb
# reuse the stock boot.bin layout (header, cmdline, MTK ROOTFS header)
RAMDISK_GZ=ramdisk.cpio.gz python3 scripts/mkboot_mtk.py out/arch/arm64/boot/Image.gz a3a40.dtb boot.bin boot-a3a40.img
fastboot boot boot-a3a40.img   # runs from RAM only, nothing is flashed
```

The bootloader must be unlocked. `fastboot boot` leaves the tablet untouched: a reboot returns to the stock kernel.
After a warm reset, the previous kernel log is in `/proc/last_kmsg` of the stock system.
