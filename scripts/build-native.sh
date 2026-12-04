#!/usr/bin/env bash
set -euo pipefail
ROOT="$PWD"
NDK="$ANDROID_NDK_HOME"
TOOL="$NDK/toolchains/llvm/prebuilt/linux-x86_64/bin"
PREFIX="$RUNNER_TEMP/mf-prefix"
mkdir -p "$PREFIX" "$ROOT/app/src/main/jniLibs/arm64-v8a"
cd "$RUNNER_TEMP"
curl -fL --retry 3 https://deb.debian.org/debian/pool/main/l/lame/lame_3.100.orig.tar.gz -o lame.tgz
tar xf lame.tgz
cd lame-3.100
CC="$TOOL/aarch64-linux-android29-clang" AR="$TOOL/llvm-ar" RANLIB="$TOOL/llvm-ranlib" ./configure --host=aarch64-linux-android --prefix="$PREFIX" --disable-shared --enable-static --disable-frontend --with-pic
make -j2 && make install
cd "$RUNNER_TEMP"
curl -fL --retry 3 https://ffmpeg.org/releases/ffmpeg-7.1.1.tar.xz -o ffmpeg.tar.xz
tar xf ffmpeg.tar.xz
cd ffmpeg-7.1.1
export PKG_CONFIG_PATH="$PREFIX/lib/pkgconfig"
./configure --prefix="$PREFIX" --target-os=android --arch=aarch64 --enable-cross-compile \
 --cc="$TOOL/aarch64-linux-android29-clang" --cxx="$TOOL/aarch64-linux-android29-clang++" \
 --ar="$TOOL/llvm-ar" --nm="$TOOL/llvm-nm" --ranlib="$TOOL/llvm-ranlib" --strip="$TOOL/llvm-strip" \
 --disable-shared --enable-static --enable-pic --disable-doc --disable-debug --disable-ffplay \
 --disable-autodetect --enable-libmp3lame --extra-cflags="-I$PREFIX/include -fPIE" \
 --extra-ldflags="-L$PREFIX/lib -pie -Wl,-z,max-page-size=16384"
make -j2 ffmpeg ffprobe
cp ffmpeg "$ROOT/app/src/main/jniLibs/arm64-v8a/libffmpeg.so"
cp ffprobe "$ROOT/app/src/main/jniLibs/arm64-v8a/libffprobe.so"
