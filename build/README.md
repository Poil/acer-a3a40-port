# LineageOS 17.1 build for the Acer A3-A40

1. `docker build -t lineage-17.1-build --build-arg UID=$(id -u) --build-arg GID=$(id -g) .`
2. Put `local_manifest.xml` in `src/.repo/local_manifests/` and run `sync.sh` in the container
   (it runs `repo init` and `repo sync`).
3. Fetch the WebView prebuilts (Git LFS):
   `cd external/chromium-webview/prebuilt/arm64 && git lfs pull` (same for `arm`).
4. Apply the MT8163 source patches of the common tree, **except** the MicroG
   signature spoofing one (not applied here):
   for each repo in `bionic hardware/interfaces system/bt system/core frameworks/base`,
   `git apply --ignore-whitespace device/amazon/mt8163-common/patches/<repo>/*.patch`.
5. Optional Google apps: clone MindTheGapps for Android 10
   (`git clone -b qoppa https://gitlab.com/MindTheGapps/vendor_gapps vendor/gapps`)
   and build with `-e WITH_GAPPS=true`. Adding them later needs a /data wipe.
6. Build: `build.sh` (full, `mka bacon`) or `build-img.sh systemimage bootimage recoveryimage`.
   Optional: `-e A3A40_ADB_KEYS=/keys/adb_keys` (mounted) to authorize a host for adb.

Install with fastboot, not with the OTA zip: the zip carries boot/recovery images
without the MediaTek headers this LK needs for the display.
`fastboot erase userdata` once (the stock /data is encrypted; LineageOS formats
an erased /data on its first boot), then `fastboot flash boot|recovery|system`.
`fastboot reboot` does not work on this LK: use `fastboot boot boot.img`.
