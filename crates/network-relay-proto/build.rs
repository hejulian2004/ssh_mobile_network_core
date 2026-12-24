//! prost-build codegen for the frozen relay.v2 wire contract.
//!
//! The .proto is vendored inside this standalone repository at
//! `protocol_vendor/relay_v2/relay_v2.proto` (synced from `ssh_mobile`'s
//! canonical `protocol/proto/relay/v2/relay_v2.proto` and verified by SHA-256).
//! Build scripts run with the package root as the working directory
//! (`crates/network-relay-proto`), so the relative path to the repository root
//! is `../../`. This path is guarded by an existence assertion here and by a
//! unit test in `src/tests/mod.rs`.
//!
//! protoc is provided by `protoc-bin-vendored` so no system protoc is needed
//! and the build is reproducible in CI.

use std::path::Path;

fn main() {
    // Path to the vendored frozen contract relative to this crate's root.
    const PROTO_DIR: &str = "../../protocol_vendor/relay_v2";
    const PROTO_FILE: &str = "../../protocol_vendor/relay_v2/relay_v2.proto";

    println!("cargo:rerun-if-changed={PROTO_FILE}");
    assert!(
        Path::new(PROTO_FILE).exists(),
        "relay v2 proto missing at {PROTO_FILE}; the vendored contract \
         must be checked in at protocol_vendor/relay_v2/relay_v2.proto"
    );

    let protoc = protoc_bin_vendored::protoc_bin_path()
        .expect("vendored protoc must be extracted for this platform");

    let mut config = prost_build::Config::new();
    config.protoc_executable(protoc);
    config
        .compile_protos(&[PROTO_FILE], &[PROTO_DIR])
        .expect("prost-build failed to compile relay.v2 relay_v2.proto");
}
