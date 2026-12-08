# Persona 2: Innocent Sin (PSP) — UMD 直读汉化补丁研究

> **目标**：让**正版日版 UMD**（ULJM-05759）从光盘启动游戏的同时显示中文汉化内容。
> 汉化内容来源：民间"完成版"汉化 ISO（基于日服下载版 NPJH50329）。
>
> 实现方式：6.60 PRO CFW 内核插件（`pspsys` 启动回调）在游戏进入前改写
> 数据字符串与少量代码/数据，使游戏从记忆棒读取汉化版 CPK 并套用汉化文本表。

## 当前状态（2026-12-08）

| 内容 | 状态 |
|---|---|
| 标题画面 | ✅ 中文 |
| 剧情 / 对话 | ✅ 中文，字形正确 |
| 设置菜单（Config） | ✅ 全部中文 |
| 鉴赏室 | ✅ 全部中文 |
| 读档 / 存档对话框 | ✅ 中文（v135 起） |
| 取名确认框「はい/いいえ」 | ❌ 仍日文（遗留） |

**推荐版本**：`plugin/p2cn_v149.prx`（383,206 B）。
保守回退：`plugin/p2cn_v138.prx`。最小版：`plugin/p2cn_v69.prx`。
完整版本表见 [`docs/20-version-index.md`](docs/20-version-index.md)。

记忆棒布局：

```
ms0:/P2CN/P2PT_ALL.CPK        原始 CN CPK（253,613,232 B，页序不重排）
ms0:/SEPLUGINS/p2cn.prx       v149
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
- **v147/v149**：修复"补丁被放进 else 分支从未执行"的缺陷，补齐文本表。

## 遗留问题：取名确认框（はい/いいえ）

已确认的事实（详见 `docs/19` §29–§32）：

- 选框文字是**游戏自绘**（字体与其他文字一致），汉化版显示「是/否」；
- 汉化版运行时缓冲里是中文码 `0x0BA5` / `0x0EDB`，我们的缓冲是 `014D 0122`（はい）；
- 选框文本**不来自** EBOOT 静态 `.data`（就地改写该表后选框不变）；
- 渲染器页号公式 `page = (code >> 8) + 13`：中文码对应页 24/27；
- 把缓冲内容就地改写为中文码后**选框文字消失**（页 24 纹理未登记）。

下一步方向：
1. 用 `plugin/p2cn_v152.prx`（诊断版）记录绘制页号，确认 page=24 是否被绘制；
2. 让"页 24 的 CN 纹理"进入渲染器页表（或找到等价的文本码改写方案）。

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
  19-menu-translation-status.md     菜单/对话框汉化全过程（§1–§32）
  20-version-index.md               版本索引 v69 → v152（推荐/实验/弃用）
plugin/
  p2cn_v69.prx                      最小版（仅 CPK 重定向）
  p2cn_v122.prx / v127.prx          菜单/鉴赏室中间版本
  p2cn_v135.prx / v138.prx          含读档对话框中文
  p2cn_v149.prx                     推荐版
  p2cn_v152.prx                     诊断版（页号记录）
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
