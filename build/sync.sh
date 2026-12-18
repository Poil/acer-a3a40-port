#!/bin/sh
set -e
git config --global user.name "Benjamin DUPUIS"
git config --global user.email poil@quake.fr
git config --global color.ui false
cd /src
[ -d .repo/manifests ] || repo init -u https://github.com/LineageOS/android.git -b lineage-17.1 --depth=1 --no-clone-bundle
repo sync -c -j8 --no-tags --no-clone-bundle --fail-fast --optimized-fetch
echo SYNC_DONE
