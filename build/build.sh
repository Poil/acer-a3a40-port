#!/bin/bash
# LineageOS 17.1 build for the Acer A3-A40, run inside the lineage-17.1-build container
set -e
cd /src
ccache -M 50G >/dev/null
source build/envsetup.sh
lunch lineage_a3a40-userdebug
mka -j${JOBS:-16} bacon
echo BUILD_DONE
