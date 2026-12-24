> Last updated: 2026-12-24

# Release Integration (Automated Prebuilt Artifacts)

Stage 1 consumes this repository directly as a Git submodule at
`ssh_mobile/native/network_core` and compiles `network-ffi` from source with
`cargo build --locked`.

Every PR merged into `main` (or manual `workflow_dispatch`) also triggers
[`.github/workflows/release.yml`](../.github/workflows/release.yml), mirroring
`ssh_mobile`'s auto-incrementing SemVer release pattern:

- Resolves the next `v<major>.<minor>.<patch>` tag from
  `crates/network-ffi/Cargo.toml` and existing `v*` tags via
  [`scripts/next_release_version.py`](../scripts/next_release_version.py).
- Generates Chinese release notes via
  [`scripts/generate_release_notes.py`](../scripts/generate_release_notes.py).
- Publishes a versioned GitHub Release containing:
  - `ssh_mobile_network_core-<tag>-contract.tar.gz` (`include/ssh_net_sdk.h`,
    `abi/exports.txt`, `docs/ABI.md`, `manifest.json`)
  - `ssh_mobile_network_core-<tag>-<triple>.tar.gz` (or `.zip` on Windows) for
    10 targets: Linux x64, Windows x64, macOS arm64/x64, iOS arm64 / sim arm64 /
    sim x64, and Android arm64 / x64 / armv7
  - `SHA256SUMS.txt`

Consumers migrating to Stage 2 prebuilt download (such as
`ssh_mobile_network_native/hook/build.dart`) should verify `SHA256SUMS.txt`
before loading any downloaded binary and may keep a local source override for
joint debugging.
