# OP13 Multi-Root Kernel

[Chinese (Simplified)](README.md) | **English**

A GitHub Actions kernel build project for **OnePlus 13 (dodge / SM8750)**, based on the official LineageOS Linux 6.6 kernel, modules, and device trees. It builds five Root variants—BakaSU, KernelSU, KernelSU-Next, SukiSU-Nova, and FinaSU—with SUSFS integration and produces AnyKernel3 flashable ZIPs. ChatGPT assisted with parts of the project development.

The project supports ThinLTO / no-LTO builds, optional NoMount and Droidspaces integration, and multi-ROM KMI / CRC verification for LineageOS, Evolution X, and crDroid. AnyKernel3 flashable ZIPs and GitHub Releases are produced after successful validation.

## Current Configuration

- **Device:** OnePlus 13 (dodge / SM8750)
- **System baseline:** LineageOS 24 / Android 17 AOSP
- **Kernel baseline:** Official LineageOS SM8750 Linux 6.6 kernel
- **Root variants:** BakaSU, KernelSU, KernelSU-Next, SukiSU-Nova, FinaSU
- **SUSFS hook implementations:** Inline Hooks for BakaSU, KernelSU, SukiSU-Nova, and FinaSU; Hybrid Hook for KernelSU-Next
- **Package format:** AnyKernel3 ZIP

## Root Variants

| Variant | Upstream Project | SUSFS Hook Implementation |
| --- | --- | --- |
| BakaSU | [Baka-SU/BakaSU](https://github.com/Baka-SU/BakaSU) | SUSFS Inline Hooks |
| KernelSU | [tiann/KernelSU](https://github.com/tiann/KernelSU) | SUSFS Inline Hooks |
| KernelSU-Next | [pershoot/KernelSU-Next](https://github.com/pershoot/KernelSU-Next) | Hybrid Hook |
| SukiSU-Nova | [shirkneko/SukiSU](https://git.nya.shirkneko.top:20003/shirkneko/SukiSU) | SUSFS Inline Hooks |
| FinaSU | [LyraVoid/FinaSU](https://github.com/LyraVoid/FinaSU) | SUSFS Inline Hooks |

The primary build base and implementation reference is [hot-YUser/OP13_AOSP_KernelSU_SUSFS](https://github.com/hot-YUser/OP13_AOSP_KernelSU_SUSFS). KernelSU-Next follows its Hybrid Hook build approach. The FinaSU and SukiSU-Nova build methods also reference [LingLuo17/OnePlus_KernelSU_SUSFS](https://github.com/LingLuo17/OnePlus_KernelSU_SUSFS).

## Features

- Independent or combined builds for five Root variants.
- SUSFS hook implementation selected according to the Root variant.
- ThinLTO and no-LTO build modes.
- Optional NoMount VFS and Droidspaces kernel support.
- Multi-ROM KMI / CRC verification for LineageOS, Evolution X, and crDroid.
- AnyKernel3 packaging and GitHub Release publishing.

## Compatibility

Primarily intended for OnePlus 13 Android 17 AOSP ROMs based on LineageOS 24 / Linux 6.6. Compatibility with other ROMs depends on their kernel versions, KMI / CRC checks, and device testing. Stock OxygenOS / ColorOS compatibility is not guaranteed.

**Note:** This project's KernelSU build may not be compatible with the original KernelSU kernel and Manager setup. Do not assume that the original KernelSU build or flashing instructions apply.

Passing multi-ROM verification does not guarantee compatibility with every ROM version or device environment. Back up your boot image and ensure that a working fastboot or recovery restore method is available before flashing.

## Usage

### Prebuilt Releases

1. Check the current kernel version with `adb shell uname -r`.
2. Open [GitHub Releases](https://github.com/LiHeYi113/OP13_AOSP_Kernel/releases).
3. Select an AnyKernel3 ZIP matching your kernel version and Root variant.
4. Confirm ROM and kernel compatibility before flashing.

### Manual Builds

Open **Actions**, select **Build Universal OP13 LineageOS Kernel & Auto Release**, click **Run workflow**, and configure the build inputs.

You can also use GitHub CLI:

```bash
gh workflow run build_universal.yml --repo LiHeYi113/OP13_AOSP_Kernel
```

## Main Build Inputs

| Input | Default | Description |
| --- | --- | --- |
| `kernel_ref` | `default` | Kernel branch or commit SHA |
| `modules_branch` | `default` | Modules and device-tree branch |
| `root_flavors` | `all` | `all`, `bakasu`, `kernelsu`, `next`, `sukisu`, or `finasu` |
| `lto_mode` | `thin` | `thin` or `none` |
| `enable_susfs` | `true` | Integrate SUSFS |
| `enable_nomount` | `false` | Enable NoMount VFS |
| `enable_droidspaces` | `false` | Enable Droidspaces kernel support |
| `build_clean_baseline` | `false` | Build a baseline without Root / SUSFS |
| `publish_release` | `true` | Publish a Release after validation |
| `custom_rom_url` | empty | Additional ROM ZIP for verification |

## Upstream Projects

- [LineageOS Kernel](https://github.com/LineageOS/android_kernel_oneplus_sm8750)
- [LineageOS Modules](https://github.com/LineageOS/android_kernel_oneplus_sm8750-modules)
- [LineageOS Device Trees](https://github.com/LineageOS/android_kernel_oneplus_sm8750-devicetrees)
- [Primary base and code reference](https://github.com/hot-YUser/OP13_AOSP_KernelSU_SUSFS)
- [FinaSU and SukiSU-Nova build reference](https://github.com/LingLuo17/OnePlus_KernelSU_SUSFS)
- [SUSFS](https://gitlab.com/simonpunk/susfs4ksu)
- [AnyKernel3](https://github.com/osm0sis/AnyKernel3)

## Acknowledgements

Thanks to the LineageOS team, Root implementation maintainers, and the developers of SUSFS, AnyKernel3, and related projects.

## Disclaimer

This project is intended for learning, research, and personal-device testing. Custom kernels may cause boot failures, data loss, or device damage. Back up important data and the original boot image before use. You are responsible for evaluating compatibility and using the software at your own risk.
