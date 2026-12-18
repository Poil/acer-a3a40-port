# A3-A40 — hardware analysis for a LineageOS port (2026-12-18)

Sources: stock `boot.bin` (kernel Image + appended DTB, extracted in `boot/`), ramdisk (`boot/ramdisk.d/`),
`system.bin` (read with debugfs), compared with mt8163-dev/android_kernel_amazon_mt8163
(Fire HD 8 2016/2017 `douglas`/`giza`, kernel 3.18.19, LineageOS 17.1, last commit 2023-05-19, file list in
`../tools/kernel-douglas.files`).

## Platform
| Item | Value |
|---|---|
| SoC | MT8163, 4× Cortex-A53, arm64 kernel (`bootopt=64S3,32N2,64N2`), 32/64-bit zygote |
| Kernel | Linux 3.18.22, built 2017-05-25, no IKCONFIG (defconfig must be rebuilt) |
| Boot image | v0 header, page 2048, kernel at 0x40080000, ramdisk at 0x44000000, tags 0x4e000000; kernel and ramdisk each carry a 512-byte MTK header; kernel = Image.gz + appended DTB (0xdc9c bytes) |
| PMIC | MT6323 |
| CPU regulator | Silergy SYM827 @ I2C 0x60 |
| GPU | Mali-T720 (midgard), `libGLES_mali.so` in /system/lib/egl |
| Wi-Fi/BT/GPS/FM | CONSYS_MT8163 (SoC-integrated combo, same as Fire HD 8) |
| Storage | eMMC 64 GB, GPT, `/data` forceencrypt (key in `metadata`), `/system` dm-verity |
| HALs | /system/lib/hw: audio/camera/gralloc/hwcomposer/gps/lights/sensors/keystore/gatekeeper `.mt8163.so` (no /vendor split, no Treble) |

## Board peripherals vs douglas kernel
| Function | A3-A40 part | In douglas kernel? | Port effort |
|---|---|---|---|
| Panel | Novatek NT71397, WUXGA 1920×1200, DSI video (`NT71397_WUXGA_DSI_VDO_NT65902`, NT65902 power IC) | No, but **reconstructed from the stock kernel**: `nt71397_wuxga_dsi_vdo_nt65902.c` (4 lanes, SYNC_EVENT video, RGB888, VSA/VBP/VFP 2/15/60, HSA/HBP/HFP 2/60/80, PLL 455, ~60 Hz; power GPIO84, reset GPIO30, VGP3 1.8 V; no DCS init table, only a DSI Turn On Peripheral) | Medium: compile and test (needs `fastboot boot` or a flash) |
| Touch | Elan eKTH3260 (`ElanTouch-irq/rst`, MTK tpd framework), stock FW `ID:FCC VER:1015` | No, but **LineageOS/android_kernel_asus_P024** (cm-14.1, 3.10.49, MSM8939) has `drivers/input/touchscreen/ekth3260/`: 37 of the 38 `eKTH3260_*`/`elan_*` symbols of the stock Acer kernel (only `elan_ic_init_work` missing) | Medium. **Disable `FW_UPDATE_IN_DRIVER` and drop the Asus `fw_data_*.i` (CPT/AUO 0x3037/0x3038/0x3044)**, or the driver may flash Asus firmware onto the Acer controller |
| Backlight | TI LP8557 @ I2C 0x2C | No MTK glue, but upstream `lp855x` driver supports LP8557 | Low |
| Charger | TI BQ24296 @ I2C 0x6B | bq24297 driver present (same family, near-identical registers) | Low |
| Rear camera | OV5670 / OV5675 (two sourcing variants) | OV5670 yes, OV5675 no | Medium (OV5675 only) |
| Front camera | GC2355 / GC2365 | GC2355 yes, GC2365 no | Medium (GC2365 only) |
| Accelerometer | ST LIS3DH | No (bma, bmi160, lsm6ds3, mc3410, mpu6050) | Low-medium |
| Magnetometer | AKM09911 | Yes | — |
| Audio codec | MT6323 internal (`mt8163-soc-codec-63xx`) | Yes | — |

## Panel datasheet cross-check
OSD Displays OSD100T2587-53TS (A.1, 2016-07-11; https://www.osddisplays.com/TI/OSD101T2587-53TS_A.1.pdf):
10.1" 1920×1200, MIPI-DSI 4 lanes, NT71397 receiver (p.11). Confirms the reconstruction:
- "Turn on peripheral" short packet 0x32 is required to light the panel (p.16, p.20) — the only command the stock driver sends.
- tV 1258–1394 lines (stock 1277), fH 69.66–78 kHz (stock ≈76.6), Tclk ≥ 2 ns / 500 MHz (stock PLL 455).
- Power timing (p.20): T2 VDD→turn-on ≥ 250 ms (stock ≈330 ms), T3 turn-on→backlight ≥ 90 ms,
  T4 backlight off→video off ≥ 50 ms, T5 ≥ 85 ms, **T7 off time before re-power ≥ 500 ms** (not enforced by stock).
- Backlight: 6 strings × 8 LEDs, 20 mA/string (max 35), VfLED ≈ 24 V (max 26.4) → LP8557 settings.
- Stock htotal 2062 is below the datasheet tH min 2108; fine in event mode since fH is in range. Keep stock values.

## Assessment
- Platform side (SoC, PMIC, GPU, connectivity, codec, regulators) matches the Fire HD 8 2016 work → reuse
  mt8163-dev device/vendor `mt8163-common`, HALs and kernel base.
- Board side needs new drivers: **panel (blocking: no display without it)** and **touch (blocking)**, then
  backlight, charger, LIS3DH, OV5675/GC2365.
- Best shortcut: Acer's GPL kernel source for the A3-A40 (Acer support site, by serial number) would contain
  all of these drivers and the board DTS directly.
- Bootloader: unlocked (2026-12-18). It refuses `fastboot reboot`/`continue`/`oem *`; `fastboot boot` untested.
