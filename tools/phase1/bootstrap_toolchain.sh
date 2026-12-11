#!/bin/bash
# Isolated native Darwin/arm64 source rebuild; no neighboring/system installation.
# GNU sources GPLv3+; libgcc is GPLv3+ with GCC Runtime Library Exception 3.1.
set -euo pipefail
task_root="$(cd "$(dirname "$0")/../.." && pwd)"
task_base="$task_root/build/phase1-toolchain"
task_cache="${SOURCE_CACHE:-$task_base/cache}"
task_jobs="${JOBS:-6}"
task_targets="${TARGETS:-m68k-elf sh-elf}"
mkdir -p "$task_base/src" "$task_base/cache"
# These are build prerequisites, never downloaded/installed implicitly.
for task_dep in 'gmp 6.3.0' 'mpfr 4.2.2' 'libmpc 1.4.1'; do
 test "$(brew list --versions "${task_dep%% *}")" = "$task_dep" || { echo "Expected $task_dep" >&2; exit 1; }
done
fetch() {
 local task_name="$1" task_hash="$2" task_url="$3"
 local task_archive="$task_base/cache/$task_name"
 if [ ! -f "$task_archive" ]; then
  if [ -f "$task_cache/$task_name" ]; then cp "$task_cache/$task_name" "$task_archive";
  else curl -fL "$task_url" -o "$task_archive"; fi
 fi
 local task_actual
 task_actual="$(shasum -a 256 "$task_archive")"
 test "${task_actual%% *}" = "$task_hash" || { echo "Hash mismatch $task_name" >&2; exit 1; }
 if [ ! -d "$task_base/src/${task_name%.tar.xz}" ]; then tar xf "$task_archive" -C "$task_base/src"; fi
}
fetch binutils-2.42.tar.xz f6e4d41fd5fc778b06b7891457b3620da5ecea1006c6a4a41ae998109f85a800 https://ftp.gnu.org/gnu/binutils/binutils-2.42.tar.xz
fetch gcc-14.2.0.tar.xz a7b39bc69cbf9e25826c5a60ab26477001f7c08d85cec04bc0e29cabed6f3cc9 https://ftp.gnu.org/gnu/gcc/gcc-14.2.0/gcc-14.2.0.tar.xz
export SOURCE_DATE_EPOCH=1796947200
export CFLAGS='-O2' CXXFLAGS='-O2'
export CPPFLAGS='-I/opt/homebrew/include' LDFLAGS='-L/opt/homebrew/lib'
for task_target in $task_targets; do
 task_prefix="$task_base/$task_target"
 export PATH="$task_prefix/bin:$PATH"
 mkdir -p "$task_base/build-$task_target-binutils" "$task_base/build-$task_target-gcc"
 cd "$task_base/build-$task_target-binutils"
 "$task_base/src/binutils-2.42/configure" --target="$task_target" --prefix="$task_prefix" --with-system-zlib --disable-nls --disable-werror --disable-gdb --disable-gprofng --without-zstd --without-debuginfod > configure.log 2>&1
 make -j"$task_jobs" MAKEINFO=true > build.log 2>&1
 make install MAKEINFO=true > install.log 2>&1
 cd "$task_base/build-$task_target-gcc"
 "$task_base/src/gcc-14.2.0/configure" --target="$task_target" --prefix="$task_prefix" --enable-languages=c --with-system-zlib --without-headers --with-newlib --disable-nls --disable-multilib --disable-shared --disable-threads --disable-libssp --disable-libquadmath --disable-libgomp --disable-libatomic --disable-libstdcxx-verbose --disable-decimal-float --disable-libvtv --disable-libsanitizer --disable-libffi --without-isl --without-zstd --with-gmp=/opt/homebrew --with-mpfr=/opt/homebrew --with-mpc=/opt/homebrew > configure.log 2>&1
 if [ "$task_target" = m68k-elf ]; then task_target_flags='-O2 -m68000 -msoft-float'; else task_target_flags='-O2 -m2 -mb'; fi
 make -j"$task_jobs" MAKEINFO=true CFLAGS_FOR_TARGET="$task_target_flags" all-gcc all-target-libgcc > build.log 2>&1
 make install-gcc install-target-libgcc MAKEINFO=true CFLAGS_FOR_TARGET="$task_target_flags" > install.log 2>&1
 "$task_prefix/bin/$task_target-gcc" --version
 done
