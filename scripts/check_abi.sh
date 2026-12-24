#!/usr/bin/env bash
# Verifies cbindgen header freshness, C/C++ compilation, export manifest parity,
# and optionally the compiled network-ffi shared library's exported ssh_net_* symbols.
set -euo pipefail

REPO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
HEADER="$REPO_ROOT/include/ssh_net_sdk.h"
EXPORTS="$REPO_ROOT/abi/exports.txt"
CONFIG="$REPO_ROOT/crates/network-ffi/cbindgen.toml"
CRATE_DIR="$REPO_ROOT/crates/network-ffi"
LIB_PATH=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --lib)
      LIB_PATH="${2:-}"
      shift 2
      ;;
    *)
      echo "Unknown argument: $1" >&2
      exit 64
      ;;
  esac
done

TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/ssh-net-abi-check.XXXXXX")"
trap 'rm -rf "$TMP_DIR"' EXIT

# Check that the committed header matches a fresh cbindgen run.
if command -v cbindgen >/dev/null 2>&1; then
  cbindgen --config "$CONFIG" --crate network-ffi --output "$TMP_DIR/ssh_net_sdk.h" "$CRATE_DIR"
  diff -u "$HEADER" "$TMP_DIR/ssh_net_sdk.h"
  echo "cbindgen header freshness: OK"
else
  echo "ERROR: cbindgen is required for ABI freshness check." >&2
  exit 69
fi

# Check that the header declares the exact symbol set frozen in abi/exports.txt.
grep -oE 'ssh_net_[a-z0-9_]+\(' "$HEADER" | tr -d '(' | sort -u > "$TMP_DIR/header_exports.txt"
diff -u "$EXPORTS" "$TMP_DIR/header_exports.txt"
echo "header export manifest parity: OK ($(wc -l < "$EXPORTS" | tr -d ' ') symbols)"

# Check clean C11 and C++17 inclusion when clang/clang++ are available.
if command -v clang >/dev/null 2>&1; then
  printf '#include "ssh_net_sdk.h"\n' | clang -std=c11 -Wall -Wextra -Werror -fsyntax-only -I"$REPO_ROOT/include" -x c -
  echo "C11 header syntax: OK"
fi
if command -v clang++ >/dev/null 2>&1; then
  printf '#include "ssh_net_sdk.h"\n' | clang++ -std=c++17 -Wall -Wextra -Werror -fsyntax-only -I"$REPO_ROOT/include" -x c++ -
  echo "C++17 header syntax: OK"
fi

# Check dynamic library exported symbols when --lib is provided.
if [[ -n "$LIB_PATH" ]]; then
  if [[ ! -s "$LIB_PATH" ]]; then
    echo "ERROR: shared library not found or empty: $LIB_PATH" >&2
    exit 66
  fi
  if [[ "$(uname -s)" == "Darwin" ]]; then
    nm -gU "$LIB_PATH" | awk '{print $NF}' | sed 's/^_//' | grep '^ssh_net_' | sort -u > "$TMP_DIR/lib_exports.txt"
  else
    nm -D --defined-only "$LIB_PATH" | awk '{print $NF}' | grep '^ssh_net_' | sort -u > "$TMP_DIR/lib_exports.txt"
  fi
  diff -u "$EXPORTS" "$TMP_DIR/lib_exports.txt"
  echo "shared library export parity ($LIB_PATH): OK"
fi
