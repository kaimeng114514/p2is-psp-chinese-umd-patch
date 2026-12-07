# UMD 直读汉化：开机重定向突破与字库结构分析

> 2026-12-07 会话记录。前一阶段结论见 `docs/16-static-analysis-final.md`。

## 1. 已解决：开机阶段重定向（关键突破）

### 1.1 问题

CN 的汉化 CPK 要替换 UMD 光盘的 `P2PT_ALL.cpk`，但游戏在**开机加载阶段**就打开 CPK
（字体也在此时加载），任何"进游戏后再补桩"的方案都太晚：

- `module_start` 里补 import 桩 → 被模块加载器覆盖（v66 日志：`s_patched` 之后查桩又是 `jr ra`）；
- 建内核线程延迟补桩 → `sceKernelCreateThread` 返回 `0x80020191`（ILLEGAL_ATTR）；
- `sctrlHENPatchSyscall` / 自读 COP0 $12 改 syscall 表 → 表结构与预期不符（匹配到的项不是游戏实际走的项）；
- 插件 v56/v57 直接崩溃：`module_start` 里按 `a += 2` 扫描内存时做非对齐 32 位读取 → MIPS Address Error；
- 且 `ms0:/SEPLUGINS/GAME.TXT` 中 p2cn.prx 长期是 `0`（禁用状态）。

### 1.2 解法：改游戏自己的 CPK 路径格式串

pspsys 的数据段里存在 CPK 路径构造用的格式串（运行时地址 `0x08C140F8`）：

```
disc0:/PSP_GAME/USRDIR/pack/%s          ← 与 "P2PT_ALL.cpk" 拼接
```

在 **pspsys 的 start-module 回调**里把它就地改成：

```
ms0:/P2CN/%s
```

这是**数据补丁**，不会被加载器覆盖，且回调在模块入口执行前生效，因此开机第一次
打开 CPK（含字体加载）就会走记忆棒。

插件版本 v69（`p2umd/plugin/main_v69.c`）实现该补丁：

- `sctrlHENSetStartModuleHandler` 回调里匹配模块名 `pspsys`；
- 扫描两个 segment（`0x00416060` + `0x00286964`）里的 `pack/%s` / `P2PT_ALL.cpk`；
- 改写格式串并 `sceKernelDcacheWritebackAll` / `sceKernelIcacheInvalidateAll`。

日志证据（`ms0:/P2CN/p2cn.log`）：

```
pspsys handler
text=08804000
fmt disc0:/PSP_GAME/USRDIR/pack/%s
fmt_off=08C140F8
fmt_new=ms0:/P2CN/%s
patched_strings=00000008
```

**实机效果：标题菜单变成中文（汉化组信息可见）** —— 证明开机重定向成功。

（另有一条完整路径常量 `disc0:...P2PT_ALL.cpk` 在 `0x08C13A60`，也一并被改，但游戏实际
用的是格式串拼接，该常量未被使用。）

### 1.3 插件版本演进（踩坑记录）

| 版本 | 做法 | 结果 |
|---|---|---|
| v56/v57 | 内存扫描定位码表（`a += 2` 非对齐读） | `module_start` 崩溃 |
| v58 | 删扫描、装 start-module handler | 补桩被加载器覆盖 |
| v59/v60 | 轮询线程 / 偏移补桩 | 线程 `ILLEGAL_ATTR`；偏移补桩被覆盖 |
| v61/v62 | `sctrlHENPatchSyscall` 钩 `sceIoOpen` | 钩子从未被调用 |
| v63/v65 | 自读 COP0 $12 syscall 表 | 表项不匹配（PRO 的 IsoFS 改了入口） |
| v66/v67 | 回调里补桩 / 每次模块启动重试 | 均被加载器覆盖 |
| v68 | 改完整路径常量 | 无效（常量未被使用） |
| **v69** | **改 `pack/%s` 格式串** | **成功：标题中文化** |

## 2. 字库结构：数据与实验

### 2.1 两份字库的容器结构

| | UMD 原版 | CN 汉化 |
|---|---|---|
| 文件大小 | 1,184,960 | 1,184,960 |
| 首个 MIG 偏移 | `0x996D`（前缀 39,277 B） | `0x5580`（前缀 21,888 B） |
| 页数 | 43 = 31 大页 + 12 小页 | 48 = 3 小页 + 32 大页 + 13 小页 |
| 大页顺序 | A6, A4, A0/B8, A6, 27×通用 | **A5(新)**, A6, A4, A0/B8, A6, 27×通用 |
| 尾部小页 | 0x700,0x6e0,0x7e0,0x3e0,0x200,0x300,0x300,0x9100,0x6a00,0x4480,0x280,0x200 | 同上 + 0x400 |

两段前缀的末尾都是"范围边界"序列：

```
UMD: ff80 ff90 ffa5 ffc0 ffd0 ffe0 fff0 ffff
CN : fff4 fff5 fff7 fff9 fffa fffb fffd ffff
```

（前缀里找不到页偏移的 u32 表，不是简单的页目录。）

CN 字库页内容与 UMD 的对应关系已确认：**CN 第 4..34 页 = UMD 第 0..30 页（逐页替换字形）**，
CN 第 35..46 页 = UMD 第 31..42 页（完全相同），另有 3 个前置小页、A5 大页、尾部 0x400 小页是新增。

### 2.2 CN EBOOT 内嵌的额外字库页（.qfont）

`.qfont.data`（VMA `0x6A0AB0`，大小 `0x8170`）内容：

```
0x000  13 × u32 调用点表（0x1F770, 0x1F95C, 0x1FBCC, ... 即 .rel.qfont 的 13 项）
0x060  MIG 页，size = 0x8100，s3 = 90/A0/B0/C0（通用字形页）
```

`.qfont.text` 在启动时通过 `0x6C24/0x6CD4/0xDA9C` 把这一页注册成额外字库页
（状态在 `.qfont.data+0x40`，handle=-1 表示未注册）。

也就是说：**CN 引擎的字库页列表比零售版多一页**。零售版没有这一页，很可能导致
页号错位——但页序重排实验（见下）表明问题没这么简单。

### 2.3 实机实验（v69 开机重定向生效后）

| 变体 | 字库内容 | 结果 |
|---|---|---|
| V1 | CN 48 页，页序 `[JP0..30][A5][小页]` | 可启动，**标题中文、对话文字全部消失** |
| V2 | CN 48 页，页序 `[A5][JP0..30][小页]` | 同上 |
| V3 | UMD 43 页结构 + CN 字形 | **卡在加载界面** |
| V4 | CN CPK + UMD 原版字库（43 页） | **卡在加载界面** |

结论：
1. 零售引擎能接受 CN 的 48 页容器（V1/V2 可启动），但**对话字形全部解析失败**；
2. 换成 UMD 的 43 页结构（V3/V4）会直接卡死 → **CN 字库的 48 页容器格式是引擎解析所需的**，
   不能简单替换成 UMD 结构；
3. 页序重排不影响"对话空白"这一症状 → 问题不在页顺序，而在**页内容/页表构建**层面。

### 2.4 待查事项（下一步）

1. 对比 CN EBOOT 与零售 EBOOT 的字库加载器（CN `0x37E224` → `0x37EDD4/0x37F910/0x380250/0x380F4C`；
   `0xD988` 注册、`0xDA9C` 纹理注册），弄清：
   - 前缀（0x5580 / 0x996D）如何被解析；
   - 页表如何建立、页号如何分配；
   - 对话字形走的是哪个页集合（0x9100/0x6a00/0x4480 这几个大页很可能是对话框/标题专用字体）。
2. 用运行中的游戏做"码表探针"：在 CN 字库加载状态下改 `table[0x9D]` 的值，看对话/名字
   是否出现字形，从而判断字形解析到底走哪条路径。
3. 研究 `.qfont` 注册的额外页是否插入到页列表首位（若是，零售侧需要等价地"插入一页"，
   可能要在 CPK 里重建 syscg 条目、调整 TOC 偏移）。

## 3. 工具与产物

- 插件：`p2umd/plugin/main_v69.c`（+ `imports_v68.S`），构建脚本 `build.sh`（WSL + pspsdk），
  产物 `p2umd/plugin/p2cn_v69.prx`（5,718 B）。
- 安装：`ms0:/SEPLUGINS/p2cn.prx`，`GAME.TXT` 中 `ms0:/seplugins/p2cn.prx 1`。
- 上传通道：psplink `pokew`（13 字/条）+ `savemem`，不需要切 USB 模式。
- 日志读取：`loadmem <addr> ms0:/P2CN/p2cn.log` + `memdump`。
- CPK 变体：`p2umd/cpk/P2PT_ALL_cn.cpk`（原版）、`_v1/_v2/_v3/_v4`、`umd_P2PT_ALL.cpk`（零售 dump）。
- 字库：`p2umd/work/{umd,cn}_syscg.bin`、`v3_syscg.bin`。
