# OP13 Multi-Root Kernel

**简体中文** | [English](README.en.md)

面向 **OnePlus 13（dodge / SM8750）** 的多 Root 内核构建项目，基于 [LineageOS 官方 SM8750 Linux 6.6 内核](https://github.com/LineageOS/android_kernel_oneplus_sm8750) 及其配套模块、设备树。

项目通过 GitHub Actions 提供五种 Root 内核构建方案：**BakaSU、KernelSU、KernelSU-Next、SukiSU-Nova 和 FinaSU**。各方案采用对应的 SUSFS Hook 实现，构建产物以 **AnyKernel3 ZIP** 形式打包。

同时提供 ThinLTO / 无 LTO 构建选项、可选 NoMount VFS 与 Droidspaces 内核支持，并对 LineageOS、Evolution X 和 crDroid 进行多 ROM KMI / CRC 兼容性验证。

## 项目状态

- **设备**：OnePlus 13（dodge / SM8750）
- **系统基线**：LineageOS 24 / Android 17 AOSP
- **内核基线**：LineageOS 官方 SM8750 Linux 6.6 内核
- **Root 方案**：BakaSU、KernelSU、KernelSU-Next、SukiSU-Nova、FinaSU
- **打包格式**：AnyKernel3 ZIP

## Root 方案

| 方案 | 上游项目 | SUSFS Hook 实现 |
| --- | --- | --- |
| BakaSU | [Baka-SU/BakaSU](https://github.com/Baka-SU/BakaSU) | SUSFS Inline Hooks |
| KernelSU | [tiann/KernelSU](https://github.com/tiann/KernelSU) | SUSFS Inline Hooks |
| KernelSU-Next | [pershoot/KernelSU-Next](https://github.com/pershoot/KernelSU-Next) | Hybrid Hook |
| SukiSU-Nova | [shirkneko/SukiSU](https://git.nya.shirkneko.top:20003/shirkneko/SukiSU) | SUSFS Inline Hooks |
| FinaSU | [LyraVoid/FinaSU](https://github.com/LyraVoid/FinaSU) | SUSFS Inline Hooks |

## 构建基础与实现参考

- **主要构建基础**：[hot-YUser/OP13_AOSP_KernelSU_SUSFS](https://github.com/hot-YUser/OP13_AOSP_KernelSU_SUSFS)
- **KernelSU-Next**：构建流程以主要构建基础为准，并采用其 Hybrid Hook 集成思路。
- **FinaSU / SukiSU-Nova**：构建方式参考 [LingLuo17/OnePlus_KernelSU_SUSFS](https://github.com/LingLuo17/OnePlus_KernelSU_SUSFS)。

## 功能

- 五种 Root 方案的独立或组合构建。
- 按 Root 方案采用对应的 SUSFS Hook 实现。
- ThinLTO 与无 LTO 构建模式。
- 可选 NoMount VFS 与 Droidspaces 内核支持。
- LineageOS、Evolution X、crDroid 多 ROM KMI / CRC 验证。
- AnyKernel3 ZIP 打包与 GitHub Release 发布。

## 兼容性

主要面向基于 LineageOS 24 / Linux 6.6 的 OnePlus 13 Android 17 AOSP ROM。其他 ROM 的兼容性以对应内核版本、KMI / CRC 检查和实际设备测试为准。不保证兼容原厂 OxygenOS / ColorOS。

**注意：** 本项目的 KernelSU 构建与原版 KernelSU 内核及其管理器的配套方式可能不兼容，不建议直接套用原版 KernelSU 的构建或刷入说明。

多 ROM 验证通过不代表所有 ROM、版本及设备环境均可正常运行。刷入前请备份 boot 镜像，并准备可用的 fastboot 或 recovery 恢复方式。

## 使用方法

### 获取预编译版本

1. 使用 `adb shell uname -r` 查看当前内核版本。
2. 前往 [GitHub Releases](https://github.com/LiHeYi113/OP13_AOSP_Kernel/releases)。
3. 选择内核版本和 Root 方案匹配的 AnyKernel3 ZIP。
4. 确认 ROM 与内核版本匹配后再刷入。

### 手动触发构建

在 **Actions** 页面选择 **Build Universal OP13 LineageOS Kernel & Auto Release**，点击 **Run workflow** 并设置构建参数。

也可使用 GitHub CLI：

```bash
gh workflow run build_universal.yml --repo LiHeYi113/OP13_AOSP_Kernel
```

## 主要参数

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `kernel_ref` | `default` | 内核分支或 Commit SHA |
| `modules_branch` | `default` | 模块和设备树分支 |
| `root_flavors` | `all` | `all`、`bakasu`、`kernelsu`、`next`、`sukisu`、`finasu` |
| `lto_mode` | `thin` | `thin` 或 `none` |
| `enable_susfs` | `true` | 集成 SUSFS |
| `enable_nomount` | `false` | 启用 NoMount VFS |
| `enable_droidspaces` | `false` | 启用 Droidspaces 内核支持 |
| `build_clean_baseline` | `false` | 构建不含 Root / SUSFS 的基准内核 |
| `publish_release` | `true` | 验证通过后发布 Release |
| `custom_rom_url` | 空 | 附加 ROM 验证 ZIP 地址 |

## 上游项目

- [LineageOS Kernel](https://github.com/LineageOS/android_kernel_oneplus_sm8750)
- [LineageOS Modules](https://github.com/LineageOS/android_kernel_oneplus_sm8750-modules)
- [LineageOS Device Trees](https://github.com/LineageOS/android_kernel_oneplus_sm8750-devicetrees)
- [SUSFS](https://gitlab.com/simonpunk/susfs4ksu)
- [AnyKernel3](https://github.com/osm0sis/AnyKernel3)

## 致谢

感谢 LineageOS、各 Root 方案、SUSFS、AnyKernel3 及相关项目维护者的工作。

## 免责声明

本项目仅用于学习、研究和个人设备测试。自定义内核可能导致设备无法启动、数据丢失或设备损坏。使用前请备份重要数据和原始 boot 镜像，并自行承担使用风险。
