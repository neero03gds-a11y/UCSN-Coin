#!/usr/bin/env bash
# x86-64 Linux. Arguments: RandomX checkout, Ravencoin checkout, output directory.
set -euo pipefail
rx=$(realpath "$1")/src
rv=$(realpath "$2")/src
here=$(dirname "$(realpath "$0")")
mkdir -p "$3"
out=$(realpath "$3")
obj=$(mktemp -d)
trap 'rm -rf "$obj"' EXIT
cd "$obj"
for f in "$rx"/*.c "$rx"/blake2/blake2b.c "$rx"/jit_compiler_x86_static.S; do
    gcc -O2 -march=native -fPIC -c "$f"
done
for f in "$rx"/*.cpp; do
    case "$f" in *jit_compiler_a64.cpp|*jit_compiler_rv64.cpp) continue;; esac
    g++ -O2 -march=native -fPIC -std=c++11 -c "$f"
done
g++ -shared -Wl,-z,defs,-z,noexecstack -o "$out/librandomx.so" ./*.o
mkdir kaw && cd kaw
lib="$rv/crypto/ethash/lib"
for f in "$lib"/ethash/primes.c "$lib"/keccak/*.c; do
    gcc -O2 -fPIC -I"$rv" -c "$f"
done
for f in "$lib"/ethash/{ethash,progpow}.cpp "$here"/kawpow.cpp; do
    g++ -O2 -std=c++14 -fPIC -I"$rv" -c "$f"
done
g++ -shared -Wl,-z,defs -o "$out/libq15kawpow.so" ./*.o
