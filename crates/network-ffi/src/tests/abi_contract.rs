//! ABI contract tests guarding the C header, export manifest, and `#[repr(C)]`
//! struct layouts exposed by `network-ffi`.

use std::collections::BTreeSet;
use std::fs;
use std::mem::{align_of, offset_of, size_of};
use std::path::PathBuf;

use crate::realtime_media::{SshNetRealtimeMediaFrameMetadata, SshNetRealtimeMediaStats};
use crate::{SshNetBuffer, SSH_NET_ABI_VERSION};

/// Returns the standalone repository root (`crates/network-ffi` -> `../..`).
fn repo_root() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../..")
}

/// Extracts every `ssh_net_*(` function declaration name from `include/ssh_net_sdk.h`.
fn header_symbols(header: &str) -> BTreeSet<String> {
    let mut symbols = BTreeSet::new();
    let bytes = header.as_bytes();
    let prefix = b"ssh_net_";
    let mut index = 0;
    while index + prefix.len() <= bytes.len() {
        if &bytes[index..index + prefix.len()] == prefix {
            let mut end = index + prefix.len();
            while end < bytes.len()
                && (bytes[end].is_ascii_lowercase()
                    || bytes[end].is_ascii_digit()
                    || bytes[end] == b'_')
            {
                end += 1;
            }
            if end < bytes.len() && bytes[end] == b'(' {
                let is_boundary = index == 0
                    || !(bytes[index - 1].is_ascii_alphanumeric() || bytes[index - 1] == b'_');
                if is_boundary {
                    symbols.insert(header[index..end].to_string());
                }
            }
            index = end;
        } else {
            index += 1;
        }
    }
    symbols
}

/// Verifies the frozen C ABI version remains `1` during non-breaking extraction.
#[test]
fn abi_version_stays_at_v1() {
    assert_eq!(SSH_NET_ABI_VERSION, 1);
}

/// Guards field offsets, sizes, and alignment for all exported `#[repr(C)]` structs.
#[test]
fn exported_c_structs_keep_fixed_layouts() {
    assert_eq!(offset_of!(SshNetBuffer, ptr), 0);
    assert_eq!(offset_of!(SshNetBuffer, len), size_of::<*mut u8>());
    assert_eq!(
        size_of::<SshNetBuffer>(),
        size_of::<*mut u8>() + size_of::<usize>()
    );
    assert_eq!(
        align_of::<SshNetBuffer>(),
        align_of::<*mut u8>().max(align_of::<usize>())
    );

    assert_eq!(offset_of!(SshNetRealtimeMediaFrameMetadata, sequence), 0);
    assert_eq!(offset_of!(SshNetRealtimeMediaFrameMetadata, timestamp), 8);
    assert_eq!(offset_of!(SshNetRealtimeMediaFrameMetadata, width), 16);
    assert_eq!(offset_of!(SshNetRealtimeMediaFrameMetadata, height), 20);
    assert_eq!(offset_of!(SshNetRealtimeMediaFrameMetadata, keyframe), 24);
    assert_eq!(size_of::<SshNetRealtimeMediaFrameMetadata>(), 32);
    assert_eq!(align_of::<SshNetRealtimeMediaFrameMetadata>(), 8);

    assert_eq!(offset_of!(SshNetRealtimeMediaStats, enqueued), 0);
    assert_eq!(offset_of!(SshNetRealtimeMediaStats, dequeued), 8);
    assert_eq!(offset_of!(SshNetRealtimeMediaStats, dropped), 16);
    assert_eq!(offset_of!(SshNetRealtimeMediaStats, keyframe_requests), 24);
    assert_eq!(offset_of!(SshNetRealtimeMediaStats, packets_sent), 32);
    assert_eq!(offset_of!(SshNetRealtimeMediaStats, packets_received), 40);
    assert_eq!(offset_of!(SshNetRealtimeMediaStats, packets_lost), 48);
    assert_eq!(offset_of!(SshNetRealtimeMediaStats, frames_recovered), 56);
    assert_eq!(offset_of!(SshNetRealtimeMediaStats, jitter_ms), 64);
    assert_eq!(offset_of!(SshNetRealtimeMediaStats, rtt_ms), 72);
    assert_eq!(offset_of!(SshNetRealtimeMediaStats, queue_depth), 80);
    assert_eq!(offset_of!(SshNetRealtimeMediaStats, queue_capacity), 84);
    assert_eq!(size_of::<SshNetRealtimeMediaStats>(), 88);
    assert_eq!(align_of::<SshNetRealtimeMediaStats>(), 8);
}

/// Ensures `include/ssh_net_sdk.h` declares the exact 41 symbols listed in `abi/exports.txt`.
#[test]
fn generated_header_matches_export_manifest() {
    let root = repo_root();
    let exports_text =
        fs::read_to_string(root.join("abi/exports.txt")).expect("read abi/exports.txt");
    let expected: BTreeSet<String> = exports_text
        .lines()
        .map(str::trim)
        .filter(|line| !line.is_empty())
        .map(str::to_string)
        .collect();
    assert_eq!(expected.len(), 41, "expected 41 frozen ssh_net_* exports");

    let header =
        fs::read_to_string(root.join("include/ssh_net_sdk.h")).expect("read include/ssh_net_sdk.h");
    let actual = header_symbols(&header);
    assert_eq!(
        actual, expected,
        "include/ssh_net_sdk.h drifted from abi/exports.txt"
    );
}
