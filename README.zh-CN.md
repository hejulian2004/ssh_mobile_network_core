> 最新更新时间：2026-12-24

<p align="center">
  <a href="./README.md">English</a> | <strong>简体中文</strong>
</p>

# ssh_mobile_network_core

从 [`hejulian2004/ssh_mobile`](https://github.com/hejulian2004/ssh_mobile) 抽取的独立 Rust 网络 SDK 仓库，通过 `network-ffi` 对外暴露统一的 C ABI 接口。

## 工作区成员（11 个 crate）

- `network-ffi`（`cdylib` + `rlib`）：统一 C ABI 边界，导出 41 个 `ssh_net_*` 函数（见 [`include/ssh_net_sdk.h`](./include/ssh_net_sdk.h) 与 [`docs/ABI.md`](./docs/ABI.md)）
- `network-core`：Peer/Path 编排、会话、Delivery/Transfer、ReliableStream、E2EE、键鼠共享与实时媒体协调
- `network-protocol`：Network Protocol V2 Protobuf 结构定义
- `network-relay-proto`：基于内置只读镜像 [`protocol_vendor/relay_v2/`](./protocol_vendor/relay_v2/SOURCE_MANIFEST.json) 生成的 Relay V2 编解码器
- `network-relay`：经鉴权的 WSS Relay 控制面/数据面客户端
- `network-identity`、`network-nat`、`network-quic`、`network-transfer`、`network-transport`、`network-webrtc`：独立传输与安全 crate

## 对外契约

- C 头文件：[`include/ssh_net_sdk.h`](./include/ssh_net_sdk.h)（由 `cbindgen` 自动生成）
- 导出符号清单：[`abi/exports.txt`](./abi/exports.txt)
- ABI 说明：[`docs/ABI.md`](./docs/ABI.md)
- Relay V2 协议镜像：`protocol_vendor/relay_v2/`（从 `ssh_mobile/protocol/` 单向同步，禁止在此直接分叉修改）
- 自动递增版本与预编译 Release 产物（每次合并 PR 到 `main` 自动发布）：[`docs/RELEASE_INTEGRATION.md`](./docs/RELEASE_INTEGRATION.md)

## 本地校验

```bash
cargo fmt --all -- --check
cargo clippy --workspace --all-targets --locked -- -D warnings
cargo test --workspace --locked -- --test-threads=1
cargo build -p network-ffi --release --locked
bash scripts/check_abi.sh --lib target/release/libnetwork_ffi.dylib # Linux 使用 .so
```

公开 crate 覆盖率门禁（9 个公开 crate，排除内部引擎 `network-core` 与 `network-relay`）：

```bash
bash scripts/check_rust_coverage.sh
```

## 许可协议

Apache-2.0 — 详见 [`LICENSE`](./LICENSE)。
