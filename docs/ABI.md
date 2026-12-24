> Last updated: 2026-12-24

# Unified C ABI Contract (`SSH_NET_ABI_VERSION = 1`)

This repository exposes a single C ABI surface from the `network-ffi` crate.
The authoritative generated header is [`include/ssh_net_sdk.h`](../include/ssh_net_sdk.h)
and the frozen exported symbol list is [`abi/exports.txt`](../abi/exports.txt) (41 functions).

## Export groups

| Group | Count | Handle / Ownership | Primary consumers |
| --- | ---: | --- | --- |
| Core runtime & Protobuf bus | 10 | `SshNetRuntimeHandle` (`void*`) + `SshNetBuffer` | `ssh_mobile_network_native` (Dart FFI) |
| Desktop input sharing (`ssh_net_input_*`) | 14 | `uint64_t` owner token bound to runtime | Dart FFI (lifecycle/LAN ticket), macOS Swift & Windows C++ runners (`dlopen`/`GetProcAddress`) |
| Realtime media endpoint (`ssh_net_realtime_media_endpoint_*`) | 4 | `SshNetRuntimeHandle` + opaque endpoint ID | Dart FFI (lifecycle only), native owners (H.264 push/pull) |
| Realtime media owner (`ssh_net_realtime_media_owner_*`) | 13 | `uint64_t` owner token bound to runtime | Dart FFI (`open`/`close`), Android/Windows C++ media bridges (`dlopen`/`GetProcAddress`) |

## Memory and lifecycle rules

- **Runtime lifecycle**: `ssh_net_runtime_create` (or
  `ssh_net_runtime_create_with_diagnostics`) -> `ssh_net_runtime_start` ->
  `ssh_net_runtime_stop` (idempotent) -> `ssh_net_runtime_destroy`.
  Wait for any polling thread/isolate to exit before calling `destroy`.
- **Buffer ownership**: Any `SshNetBuffer` returned by Rust (for example from
  `ssh_net_runtime_poll_event`) must be released once via `ssh_net_buffer_free`.
  Caller-provided command buffers are copied synchronously during the call.
- **Media & input owners**: `uint64_t` owner tokens are invalidated automatically
  before a runtime finishes `stop` or `destroy`; callers must never reuse a
  stale token or pass raw media frames through Dart.
- **Error codes**:
  - General runtime bus functions return `0` on success (or `1` on event polled),
    negative values on failure (`-1` invalid argument, `-2` decode/runtime error,
    `-3` lifecycle/state error, `-4` stopped, `-5` oversized event, `-6` duplicate
    command ID, `-7` pending cap, `-99` caught panic).
  - Realtime media functions use the dedicated `SSH_NET_REALTIME_MEDIA_STATUS_*`
    constants (`-1` to `-12`) and `1` for `NO_FRAME` / `FRAME_DROPPED`.

## Compatibility and evolution

- Stage 1 extraction preserves every existing `ssh_net_*` symbol and `#[repr(C)]`
  struct layout (`SshNetBuffer`, `SshNetRealtimeMediaFrameMetadata`,
  `SshNetRealtimeMediaStats`).
- Regenerate `include/ssh_net_sdk.h` via `cbindgen` whenever `crates/network-ffi`
  changes, and verify with `bash scripts/check_abi.sh --lib <path-to-lib>`.
- Breaking changes (renaming symbols, changing struct fields/layouts, or
  unifying handle types into a single v2 table) require bumping
  `SSH_NET_ABI_VERSION` and coordinating all consumer repositories.
