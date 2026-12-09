# Persona 2: Innocent Sin (PSP) — UMD 直读汉化补丁研究

> **目标**：让**正版日版 UMD**（ULJM-05759）从光盘启动游戏的同时显示中文汉化内容。
> 汉化内容来源：民间"完成版"汉化 ISO（基于日服下载版 NPJH50329）。
>
> 实现方式：6.60 PRO CFW 内核插件（`pspsys` 启动回调）在游戏进入前改写
> 数据字符串与少量代码/数据，使游戏从记忆棒读取汉化版 CPK 并套用汉化文本表。

## 📦 发布版（Release）

**版本 1.0** — 全中文、房间与地图帮助均正常：见 [`release/v1.0`](release/v1.0/README.md)

| 内容 | 文件 |
|---|---|
| 汉化插件 1.0 | [`release/v1.0/p2cn.prx`](release/v1.0/p2cn.prx) |
| 启用配置 | [`release/v1.0/GAME.TXT`](release/v1.0/GAME.TXT) |
| 安装说明 | [`release/v1.0/使用说明.txt`](release/v1.0/使用说明.txt) |
| 校验值 | [`release/v1.0/SHA256SUMS.txt`](release/v1.0/SHA256SUMS.txt) |

汉化数据包 `P2PT_ALL.CPK`（253,613,232 B）超出 GitHub 单文件限制，未入库；
可从汉化 ISO 用 [`tools/extract_cn_cpk.py`](tools/extract_cn_cpk.py) 提取
（偏移 `0x42DB7800`，SHA256 `490d6c…`，详见发布版说明）。

## 当前状态（2026-12-08）

| 内容 | 状态 |
|---|---|
| 标题画面 | ✅ 中文 |
| 剧情 / 对话 | ✅ 中文，字形正确 |
| 设置菜单（Config） | ✅ 全部中文 |
| 鉴赏室 | ✅ 全部中文 |
| 读档 / 存档对话框 | ✅ 中文（v135 起） |
| 取名确认框「はい/いいえ」 | ✅ 中文「是/否」（v157/v158） |
| 教室 / 中庭 / 楼层切换 | ✅ 正常（v165 起） |
| 地图界面「帮助」 | ✅ 全中文、不卡（v169） |

**推荐版本**：`plugin/p2cn_v169.prx`（387,966 B，全部界面中文）。
历史版本：`v167`（图例差一词）、`v158`（选框已修）、`v149`（无选框修复）、`v69`（最小版）。
完整版本表见 [`docs/20-version-index.md`](docs/20-version-index.md)。

记忆棒布局：

```
ms0:/P2CN/P2PT_ALL.CPK        原始 CN CPK（253,613,232 B，页序不重排）
ms0:/SEPLUGINS/p2cn.prx       v169
ms0:/SEPLUGINS/GAME.TXT       ms0:/seplugins/p2cn.prx 1
```

---

## 一句话结论

汉化补丁**不是纯数据补丁**：它更换 CPK，并往 EBOOT 增加 4 个节
（`.p2linda.text/rodata`、`.qfont.text/data`）、用**重定位**改写少量代码
（绘制入口、排版入口、码表引用）。

本插件在 UMD 直读条件下复刻了这些修改：

1. **CPK 重定向**：改写启动前数据字符串
   `disc0:/PSP_GAME/USRDIR/pack/%s` → `ms0:/P2CN/%s`；
2. **代码差异**：39 处（2 处跳进新增段 + 37 处码表引用）；
3. **码表**：`0x3D246C`（v99 起 0x2000 B，v138 起 0x4000 B 的 `.rodata` 文本块）；
4. **文本表**：按段移植 CN 运行时 `.data`（v114 → v149 逐步补齐），菜单/鉴赏室中文；
5. **系统对话框**：memset 返回钩子把 `SceUtilityDialogParam.base.language` 写为 11
   （中文），使读档/存档对话框中文化（v135）。

## 关键机制

| 机制 | 说明 |
|---|---|
| CN CPK 重定向 | 插件内核态改写 `.data` 里的路径格式串，游戏首次打开 CPK（含字体）即走 ms0 |
| 运行时内存映射 | `state_offset = ram_addr - 0x08800000 + 0x800048`（PPSSPP 存档 + 7z 解 zstd） |
| 模块基址 | `0x08804000`；运行地址 = VMA + 0x08804000 |
| 文本编码 | 游戏文本为 BE u16 码流，`FF03` 作终止；渲染页号 `page = (code >> 8) + 13` |
| 新增段 | 运行时已重定位，必须用运行时字节而非 EBOOT 文件字节 |
| 系统对话框语言 | 由 `SceUtilityDialogParam.base.language` 决定，非系统语言 |

## 已完成的工作

- **v69**：CPK 路径重定向成功，标题/剧情/对话中文；
- **v99**：修复码表引用，对话字形正确；
- **v114–v122**：按段移植 `.data` 文本表，设置菜单与鉴赏室全部中文；
- **v135**：memset 返回钩子写 `language=11`，读档/存档对话框中文；
- **v147/v149**：修复"补丁被放进 else 分支从未执行"的缺陷，补齐文本表；
- **v157/v158**：定位并改写 `.rodata` 中的「はい/いいえ」字符串，取名确认框变中文。

## 取名确认框（已解决）

突破方法（详见 `docs/19` §33）：放弃文件偏移推算，改用运行时内存搜索

```
pspsh: findhex 0x08800000 0x01800000 014D0122
  → 0x08BFDEC4（= VMA 0x3F9EC4，はい）
```

同表相邻：`VMA 0x3F9EBC` = いいえ。两处在 `.rodata` 靠后区域，**在已移植的
16KB 码表块之外**；CN 与零售该表布局不同，不能整段照搬，只能逐串就地改写：

```
0x3F9EBC: 0E DB FF 03  （否）
0x3F9EC4: 0B A5 FF 03  （是）
```

## 地图帮助（已解决，v169）

- 图例块 `.data 0x49B800` 为“文本 + 指针数组”混合：文本取 CN、**指针必须保留零售**，
  整块使用 CN 指针会导致打开帮助即硬挂；
- 最后用模拟器进程内存（`ReadProcessMemory`）取到 CN 运行时准确值，
  2 段 240 字节修正后图例全中文；
- 房间加载问题则通过补齐 `.rodata` 剩余差异（14 段 3.6KB）解决（v165）。

## 目录

```
docs/
  01-patch-analysis.md              汉化补丁构成逆向
  02-io-architecture-and-redirect.md PSP I/O 分层与 UMD 驱动拦截
  03-experiment-log.md              v1 → v21 插件实验全记录
  04-eboot-injection-plan.md        字库注入方案
  05-build-environment.md           无 devkitPro 的 PRX 构建
  06-isofs-stage-and-conclusion.md  isofs 阶段实验与结论
  07-import-stub-hooking.md         导入桩钩子方案
  08-ark4-stage-and-final-verdict.md ARK-4 阶段与 syscall 派发判定
  09-retail-vs-cn-eboot.md          零售版 vs CN 版 EBOOT 对比
  10-cn-patch-algorithm.md          汉化补丁算法（p2linda/qfont）
  11-user-mode-trampoline.md        用户态跳板
  12-retail-function-search.md      零售版函数搜索
  13-psplink-setup.md               PSPLINK 真机调试环境
  14-umd-redirect-success.md        UMD 直读汉化成功（数据面）
  15-umd-codetable-investigation.md 码表定位（一）
  16-static-analysis-final.md       静态分析收尾
  17-umd-boot-redirect.md           开机重定向突破 + .qfont 机制
  18-final-solution.md              早期可用方案（v69 + 原始 CN CPK）
  19-menu-translation-status.md     汉化全过程（§1–§35：含选框突破、地图帮助问题）
  20-version-index.md               版本索引 v69 → v158（推荐/实验/弃用）
plugin/
  p2cn_v69.prx                      最小版（仅 CPK 重定向）
  p2cn_v122.prx / v127.prx          菜单/鉴赏室中间版本
  p2cn_v135.prx / v138.prx          含读档对话框中文
  p2cn_v149.prx                     无选框修复的回退版
  p2cn_v157.prx / v158.prx          推荐版（选框已修复）
  p2cn_v152.prx / v100.prx          诊断/基线版本
  sources/                          全部插件 C 源码、生成脚本、数据头文件
tools/                              逆向/分析脚本（CPK、存档解压、差异对比等）
```

## 环境与复现

- PSP：6.60 PRO / ARK-4，psplink 作为游戏插件（调试用）；
- 构建：WSL + pspsdk（`plugin/sources/build.sh`，环境变量
  `SRC/OUT/PSPSDK`），源码与数据头文件需一并放入构建目录；
- 分析：PPSSPP 即时存档（zstd）+ `7z x` 解压，配合 `tools/` 脚本；
- 实机调试：`psplinkusb` + `pspsh`（`bpset`/`memdump`/`findhex`/`scrshot` 等）。

## 参考

- 外部研究项目（字库格式、编码公式、工具）：
  `Lazusion/persona2-innocent-sin-cn-hanization-ai-research`
  （MIT；本仓库 `docs/19` 记录了其要点与可复用工具）。
