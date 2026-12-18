# Build environment for LineageOS 17.1 (Android 10): Ubuntu 20.04 still ships
# python2 and the 32-bit/ncurses5 libraries the 17.1 build expects.
FROM ubuntu:20.04
ENV DEBIAN_FRONTEND=noninteractive LANG=C.UTF-8 LC_ALL=C.UTF-8
RUN apt-get update && apt-get install -y --no-install-recommends \
      bc bison build-essential ccache curl flex g++-multilib gcc-multilib git git-lfs \
      gnupg gperf imagemagick lib32ncurses5-dev lib32readline-dev lib32z1-dev \
      liblz4-tool libncurses5 libncurses5-dev libsdl1.2-dev libssl-dev libxml2 \
      libxml2-utils lzop pngcrush rsync schedtool squashfs-tools xsltproc zip unzip \
      zlib1g-dev python2 python-is-python2 python3 openssh-client ca-certificates sudo \
    && rm -rf /var/lib/apt/lists/* \
    && curl -fsSL https://storage.googleapis.com/git-repo-downloads/repo -o /usr/local/bin/repo \
    && chmod a+rx /usr/local/bin/repo
ARG UID=1000
ARG GID=1000
RUN groupadd -g $GID build && useradd -m -u $UID -g $GID -s /bin/bash build
USER build
WORKDIR /src
ENV USE_CCACHE=1 CCACHE_DIR=/ccache CCACHE_EXEC=/usr/bin/ccache
