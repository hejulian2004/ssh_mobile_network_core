#!/usr/bin/env bash
# Runs the 90% line coverage gate for the 9 public Rust SDK crates.
# network-core and network-relay remain internal engine crates tested by the
# ordinary workspace test/clippy gate.
set -euo pipefail

REPO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
MINIMUM="${RUST_SDK_COVERAGE_MINIMUM:-90}"
RUN_DIR="$(mktemp -d "${TMPDIR:-/tmp}/ssh-net-rust-coverage.XXXXXX")"
KEEP_ARTIFACTS="${RUST_SDK_KEEP_COVERAGE_ARTIFACTS:-0}"

RUST_SDK_PACKAGES=(
  network-ffi
  network-identity
  network-nat
  network-protocol
  network-quic
  network-relay-proto
  network-transfer
  network-transport
  network-webrtc
)

cleanup() {
  if [[ "$KEEP_ARTIFACTS" == "1" ]]; then
    printf 'Rust SDK coverage artifacts retained at %s\n' "$RUN_DIR"
  else
    rm -rf "$RUN_DIR"
  fi
}
trap cleanup EXIT

if ! [[ "$MINIMUM" =~ ^[0-9]+([.][0-9]+)?$ ]]; then
  echo "RUST_SDK_COVERAGE_MINIMUM must be numeric: $MINIMUM" >&2
  exit 64
fi
for command_name in cargo cargo-llvm-cov; do
  if ! command -v "$command_name" >/dev/null 2>&1; then
    echo "$command_name is required for Rust SDK coverage." >&2
    exit 69
  fi
done

rust_profile="$RUN_DIR/rust-sdk.lcov"
rust_package_args=()
for package_name in "${RUST_SDK_PACKAGES[@]}"; do
  rust_package_args+=(--package "$package_name")
done

(
  cd "$REPO_ROOT"
  cargo llvm-cov "${rust_package_args[@]}" --locked --all-features --no-fail-fast \
    --lcov --output-path "$rust_profile"
)

rust_coverage="$(awk '
  function selected(path, crate) {
    return path ~ ("/crates/" crate "/") &&
      crate != "network-core" && crate != "network-relay" &&
      path !~ /(^|\/)target\// && path !~ /(^|\/)build\.rs$/
  }
  /^SF:/ {
    source = substr($0, 4)
    crate = source
    sub(/^.*\/crates\//, "", crate)
    sub(/\/.*$/, "", crate)
    scoped = selected(source, crate)
    found = 0
    hit = 0
  }
  /^LF:/ { if (scoped) found += substr($0, 4) }
  /^LH:/ { if (scoped) hit += substr($0, 4) }
  /^end_of_record/ {
    if (scoped) { total_found += found; total_hit += hit }
    scoped = 0
  }
  END {
    if (total_found == 0) exit 65
    printf "%d/%d %.2f%%", total_hit, total_found, 100 * total_hit / total_found
  }
' "$rust_profile")"

printf 'Rust SDK line coverage: %s\n' "$rust_coverage"
rust_percent="${rust_coverage##* }"
rust_percent="${rust_percent%\%}"
if ! awk -v value="$rust_percent" -v minimum="$MINIMUM" 'BEGIN { exit !(value + 0 >= minimum + 0) }'; then
  echo "Rust SDK coverage is below ${MINIMUM}%." >&2
  awk '
    /^SF:/ { source = substr($0, 4); scoped = (source ~ /\/crates\/(network-ffi|network-identity|network-nat|network-protocol|network-quic|network-relay-proto|network-transfer|network-transport|network-webrtc)\//); misses = "" }
    /^DA:/ { if (scoped) { split(substr($0, 4), fields, ","); if ((fields[2] + 0) == 0) misses = misses (misses == "" ? "" : ", ") fields[1] } }
    /^end_of_record/ { if (scoped && misses != "") print "Uncovered " source ": " misses; scoped = 0 }
  ' "$rust_profile"
  exit 1
fi

printf 'Rust SDK coverage gate passed at %s (minimum %s%%).\n' "$rust_coverage" "$MINIMUM"
