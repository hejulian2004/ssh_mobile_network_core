> Last updated: 2026-12-24

# Repository Maintenance Rules

- This repository owns the Rust network core and the unified `network-ffi` C ABI
  (`include/ssh_net_sdk.h`, `abi/exports.txt`, `SSH_NET_ABI_VERSION = 1`).
- Do **not** modify `protocol_vendor/relay_v2/` directly. Wire changes originate
  in `hejulian2004/ssh_mobile`'s `protocol/` directory and are synced via
  `check_network_core_protocol_vendor.sh --sync` (or `.ps1`) with SHA-256
  manifest updates.
- Do **not** break any existing `ssh_net_*` signature or `#[repr(C)]` struct
  layout without bumping `SSH_NET_ABI_VERSION` and coordinating all consumers
  (`ssh_mobile_network_native`, `realtime_media_android`,
  `realtime_media_windows`, macOS/Windows input-sharing runners).
- Regenerate `include/ssh_net_sdk.h` whenever `crates/network-ffi` changes and
  run `bash scripts/check_abi.sh --lib <shared-library>`.
- Record every `cargo-audit` exception in `.cargo/audit.toml` with full
  rationale and blocking dependency chain; never widen ignores silently.
- Keep secrets and user-private data out of source, logs, tests, and fixtures.
- Maintained Markdown begins with `> Last updated: YYYY-MM-DD` (English) or
  `> 最新更新时间：YYYY-MM-DD` (Chinese).
