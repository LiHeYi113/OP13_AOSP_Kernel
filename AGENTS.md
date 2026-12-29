# AGENTS.md：OP13_AOSP_KernelSU 通用建置仓维护约定

本仓库是基于 [hot-YUser/OP13_AOSP_KernelSU_SUSFS](https://github.com/hot-YUser/OP13_AOSP_KernelSU_SUSFS) 二次修改的 OnePlus 13（`dodge` / `SM8750`）内核构建项目，不是从零独立开发。该仓库是直接代码上游；LineageOS 官方内核源码、各 Root 方案、SUSFS 和打包工具则保留各自的原始上游关系。

项目研发过程中，维护者使用 ChatGPT 辅助梳理公开资料、讨论方案、分析构建日志、归纳文档及编写辅助代码。ChatGPT 不是代码上游或官方维护者；任何生成内容都必须结合实际源码审查，构建和设备测试结果优先。不得将未经验证的建议描述为已验证功能。

本仓库為 **OnePlus 13 (`dodge`, `sm8750`) LineageOS 24 / Android 17 AOSP 通用 Built-in 五方案 Root（BakaSU / KernelSU / KernelSU-Next / SukiSU-Nova / FinaSU）+ SUSFS 核心自動建置倉**，不綁定任何單一第三方 ROM 的 `.config` 或 `LOCALVERSION`。

## 執行架構與職責邊界

- **核心建置與多 ROM 驗證**：`.github/workflows/build_universal.yml` 預設自動跟隨 `LineageOS/android_kernel_oneplus_sm8750` 預設分支（`default`，目前 `lineage-24.0`），以純原生三段 defconfig ＋ `ThinLTO` ＋ 五套 Root（`BakaSU`、`tiann/KernelSU`、`KernelSU-Next`、`SukiSU-Nova`、`FinaSU`）＋ `WildKernels` 1:1 對齊的 `SUSFS (gki-android15-6.6)` 並行矩陣編譯，Root 均採 SUSFS Inline Hook，並由 `.github/scripts/verify_multi_rom.py` 動態串流驗證最新官方 **LineageOS**、**Evolution X**、**crDroid** 全量 `.ko` 符號 CRC（先核對核心版本；尚未更新核心的 ROM 僅標記不阻斷發版，同版 ROM 任一符號不符即阻斷）。通過門禁後由 `publish_release` 依 `root_flavors` 建立帶 UTC 時間戳的 Annotated Tag 並採雙模式發版：`all` 合併發布單一 5 檔合集 Release（Tag `<KVER>-<YYYYMMDD>-<HHMM>`，標題 `OnePlus13 LineageOS Kernels <KVER> · BakaSU <Code> / KernelSU <Code> / KernelSU-Next <Code> / SukiSU-Nova <Code> / FinaSU <Code> & SUSFS <Ver> · <YYYY-MM-DD>`）；單套 `bakasu`/`kernelsu`/`next`/`sukisu`/`finasu` 則發布單檔 Release（Tag `<KVER>-<YYYYMMDD>-<HHMM>-<slug>`，標題 `OnePlus13 LineageOS Kernels <KVER> · <Variant> <Code> & SUSFS <Ver> · <YYYY-MM-DD>`），資產檔名皆為 `AK3-OP13-<BRANCH>-<KVER>-<Variant>_<Code>-SUSFS_<Ver>.zip`。
- **外部上游監聽**：由維護者自架的外部獨立監聽服務管理，設定不在本倉庫。現有文件所述的 9 個上游監聽清單屬舊配置；本次工作流已新增 SukiSU-Nova 與 FinaSU 構建，但外部監聽服务是否已加入這兩個上游，仍需維護者另行確認與同步。不得據此宣稱兩套新增方案已具備獨立自動觸發。外部服務的主機連線資訊、路徑與憑證不記載於公開倉庫。
- **硬規則**：
  1. 除非使用者明確要求刷機，不動任何 Android 實機。
  2. 所有 CLI、SSH 與 `gh run watch` 指令皆須設明確超時上限。
  3. 嚴禁在 `CRC FAIL` 時強行發布 Release；維持純 LineageOS 通用定位，不把單一 ROM 的 `.config` 或 CRC JSON 綁死回倉庫主線。
  4. 不得擅自加入 TCP Brutal、FQ 或其他額外網絡優化功能；除非維護者明確要求，網絡配置沿用內核基線。

---

## 常見任務路由

### 情境 1：手動觸發最新或特定 `6.6.z` 通用版建置

1. 確認目標 `kernel_ref`（預設 `default` 自動跟隨 LineageOS 預設分支；若要補編歷史 `6.6.z`，先用 GitHub API 查 `repos/LineageOS/android_kernel_oneplus_sm8750/commits?path=Makefile` 並確認該 Commit 同時包含 `arch/arm64/configs/vendor/oplus/sun_perf.config`）。
2. 觸發建置並設超時監控（`ThinLTO` 約 26 分鐘，`LTO_NONE` 約 16 分鐘）：
   ```bash
   gh workflow run build_universal.yml --repo LiHeYi113/OP13_AOSP_KernelSU \
     -f kernel_ref="<BRANCH_OR_40SHA>" -f lto_mode="thin" -f publish_release=true
   ```
3. 確認 Actions 全綠、多 ROM 驗證表同小版全數 `PASS (100%)`、且對應 Release（`all` 為 `<KVER>-<YYYYMMDD>-<HHMM>` 5 檔合集；單套為 `<KVER>-<YYYYMMDD>-<HHMM>-<slug>` 單檔）已上架，回報 Release 連結與摘要。

### 情境 2：排錯 SUSFS Inline 補丁衝突（`Integrate SUSFS` 失敗）

1. 官方 `tiann/KernelSU` 保留原有自動相容保護；FinaSU 使用自身 Inline Hook Kconfig 與 Manager 簽名證書適配，SukiSU-Nova 使用 `builtin` 分支及 UAPI 同步：若 `10_enable_susfs_for_ksu.patch` 尚未跟進 `tiann/KernelSU@main` 最新重構，單套觸發會乾淨略過並於 Step Summary 註記等待 `simonpunk` 同步，五版齊發則自動回退至最近 50 筆中最新一筆零衝突提交編譯。
2. 若為 `50_add_susfs_in_gki-android15-6.6.patch` 或超過 50 筆均無法套用，從失敗 Run 下載 Artifact 中的 `rejects/*.rej` 與 `susfs_patch.log`，對照 `LineageOS/android_kernel_oneplus_sm8750` 最新樹的上下文與 `simonpunk/susfs4ksu` 補丁回報修補方案。

### 情境 3：排錯多 ROM KMI 門禁失敗（`CRC FAIL`）

1. 下載失敗 Run 的 `crc_verification_report.txt`，定位不符符號與受影響 ROM／`.ko`。
2. 立刻觸發基準二分測試（不發版）：
   ```bash
   gh workflow run build_universal.yml --repo LiHeYi113/OP13_AOSP_KernelSU \
     -f build_clean_baseline=true -f publish_release=false -f lto_mode="none"
   ```
3. 判讀結果：
   - 基準 `PASS`、開 SUSFS `FAIL` → SUSFS 新提交破壞 KABI，回報需釘回前一穩定 `susfs4ksu` Commit 或調整補丁。
   - 基準即 `FAIL` → 檢查目標 ROM 是否升級了 AOSP Clang 主版號（比對 `CONFIG_CC_VERSION_TEXT` 更新 `clang_url`）、開啟 `CONFIG_MODULE_SIG_FORCE=y`、或私有魔改了公開結構體。

### 情境 4：外部上游監聽觸發契約（`repository_dispatch`）

- 本倉 `.github/workflows/build_universal.yml` 接收 `event_type: upstream-updated` 的 `repository_dispatch` 觸發，支援 `client_payload` 欄位：`kernel_ref`、`root_flavors`、`lto_mode`、`publish_release`、`changelog_md`。
- 外部監聽服務的主機位址、部署路徑、設定檔位置與存取權杖皆屬私人基礎設施資訊，嚴禁寫入公開倉庫；若需變更監聽清單或檢視服務狀態，請直接向維護者確認。
