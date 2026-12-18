#!/bin/bash
# Rebuild only some images: build-img.sh <targets...>
set -e
cd /src
source build/envsetup.sh
lunch lineage_a3a40-userdebug
mka -j${JOBS:-16} "$@"
echo BUILD_DONE
