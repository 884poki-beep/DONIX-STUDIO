#!/usr/bin/env bash
set -euo pipefail
revision=c794856b537758a3d300757db2e5e31685a822c2
root="$(cd "$(dirname "$0")/.." && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
git init -q "$work/world"
git -C "$work/world" fetch --depth=1 https://github.com/mmorise/World.git "$revision"
git -C "$work/world" checkout -q FETCH_HEAD
test "$(git -C "$work/world" rev-parse HEAD)" = "$revision"
src="$work/world/src"
files=("$src"/{harvest,dio,stonemask,cheaptrick,d4c,synthesis,common,fft,matlabfunctions}.cpp)
adapter="$root/app/src/main/cpp/donix_world.cpp"
g++ -std=c++11 -O2 -DDONIX_WORLD_TEST -I"$src" "$adapter" "${files[@]}" -o "$work/world-test"
"$work/world-test"
sdk="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-/usr/local/lib/android/sdk}}"
ndk=28.2.13676358
if [ ! -d "$sdk/ndk/$ndk" ]; then
  (yes || true) | "$sdk/cmdline-tools/latest/bin/sdkmanager" --sdk_root="$sdk" --licenses >/dev/null
  "$sdk/cmdline-tools/latest/bin/sdkmanager" --sdk_root="$sdk" "ndk;$ndk"
fi
bin="$sdk/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin"
for pair in 'arm64-v8a:aarch64-linux-android' 'armeabi-v7a:armv7a-linux-androideabi' 'x86_64:x86_64-linux-android' 'x86:i686-linux-android'; do
  abi="${pair%%:*}"; target="${pair#*:}"
  dest="$root/app/src/main/jniLibs/$abi"
  mkdir -p "$dest"
  "$bin/${target}26-clang++" -std=c++11 -O2 -fPIC -shared -static-libstdc++ -Wl,-z,max-page-size=16384 -I"$src" "$adapter" "${files[@]}" -o "$dest/libdonix_world.so"
  "$bin/llvm-readelf" -Ws "$dest/libdonix_world.so" > "$work/symbols.txt"
  grep 'Java_jp_donix_studio_MainActivity_nativeWorld' "$work/symbols.txt" >/dev/null
done
cp "$work/world/LICENSE.txt" "$root/app/src/main/assets/WORLD-LICENSE.txt"
