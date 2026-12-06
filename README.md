# Persona 2: Innocent Sin (PSP) — UMD 直读汉化补丁研究

> 目标：让 **正版日版 UMD**（ULJM-05759）在读取光盘启动游戏的同时，显示中文汉化内容。
> 汉化内容来源：民间"完成版"汉化 ISO（基于日服下载版 NPJH50329 制作）。
>
> **状态：UMD 直读汉化已在真机打通（2026-12，v53 + 手动补桩），中文已能显示**。
> 当前只剩两件事：插件自动补桩、台词错位的成因（已排除 CPK 文件顺序，收敛到
> 文本编码/字库链路）。详见 [docs/14-umd-redirect-success.md](docs/14-umd-redirect-success.md)
> 与 [docs/15-umd-codetable-investigation.md](docs/15-umd-codetable-investigation.md)。

## 一句话结论

这个汉化补丁**不是纯数据补丁**。它除了替换 242 MB 的 `P2PT_ALL.cpk`，还往 EBOOT 里加了
4 个节（自定义中文字库 + 字体加载钩子 + 文本签名，约 49 KB）和一条跳转指令。
所以 UMD 直读必须同时解决 **数据重定向** 和 **运行时代码注入** 两件事。
（`docs/15` 修正：`.p2linda.rodata` 那 14.6 KB 不是码表，是台词文本签名。）

## 目录

```
docs/
  01-patch-analysis.md          汉化补丁构成逆向（CPK / ISO 布局 / EBOOT 新增节）
  02-io-architecture-and-redirect.md   PSP I/O 分层与 UMD 驱动拦截方案
  03-experiment-log.md          v1 → v21 插件实验全记录（含关键日志）
  04-eboot-injection-plan.md    字库注入的实现方案
  05-build-environment.md       没有 devkitPro 时如何构建 PSP kernel PRX
  06-isofs-stage-and-conclusion.md  isofs 阶段（v22–v26）实验与最终结论
  07-import-stub-hooking.md     导入桩钩子方案
  08-ark4-stage-and-final-verdict.md  ARK-4 阶段与 syscall 派发判定
  09-retail-vs-cn-eboot.md      零售版 vs CN 版 EBOOT 逐点对比
  10-cn-patch-algorithm.md      汉化补丁算法说明书（p2linda/qfont 拆解）
  11-user-mode-trampoline.md    用户态跳板实现
  12-retail-function-search.md  零售版函数搜索记录
  13-psplink-setup.md           PSPLINK 真机调试环境
  14-umd-redirect-success.md    UMD 直读汉化成功（数据面）
  15-umd-codetable-investigation.md  码表定位（一）：CPK 复核与“错位”收敛
  16-static-analysis-final.md   静态分析收尾：钩子语义、码表本体与实机测试清单
plugin/
  sources/                     插件的 C 源码（按版本编号）
  imports/                     导入桩（SystemCtrlForKernel / IoFileMgrForKernel / UtilsForKernel）
  build.sh                     构建脚本
build/                         已编译的 PRX（我们自己的代码）
tools/                         逆向/分析用 Python 脚本
  cpk_toc.py                   CPK/@UTF 解析 + 无头 CRILAYLA 解压（修正版）
```

## 已确认的事实

| 项目 | 数值 |
|---|---|
| UMD 游戏 ID | `ULJM-05759`（Persona 2: Tsumi, 2011-04-14, v1.01） |
| 汉化 ISO 的 DISC_ID | `NPJH50329`（日服下载版） |
| 汉化 ISO 大小 | 1,629,788,160 B |
| 汉化 ISO 内原版 CPK | 偏移 `0x21EE0000`，249,856,176 B（= UMD 原盘 LBA `0x43DC0` 处） |
| 汉化 ISO 内汉化 CPK | 偏移 `0x42DB7800`，253,613,232 B |
| 游戏内建文件表 | CPK: `disc0:/sce_lbn0x43dc0_size0xee454b0`（与上面完全吻合） |
| 汉化补丁新增 EBOOT 节 | `.p2linda.text` 664 B / `.p2linda.rodata` 14.6 KB / `.qfont.text` 1.2 KB / `.qfont.data` 33.1 KB（MIG 字形图集） |
| 新增钩子指令 | VMA `0x0D4DF8`（模块基址 `0x08804000`）被改成跳转，目标 `.p2linda.text` |

## 已经跑通的

- 汉化 ISO 结构完整解析（ISO9660 目录、两份 CPK、EBOOT 节表与重定位表）
- 自带工具链构建 PSP kernel PRX（见 `docs/05`）
- **UMD 驱动函数表接管**：`sctrlHENFindDriver("umd")` → 替换 `IoDevctl`，实测能收到每一次原始扇区读请求，LBA→字节偏移换算正确
- 在真机（6.60 PRO-B10）上反复验证插件的加载、钩子安装与日志落盘

## 卡住的地方

在 UMD 驱动回调里读记忆棒文件会死锁：

| 版本 | 做法 | 结果 |
|---|---|---|
| v19 | 回调里 `sceIoOpen` | 卡死 |
| v20 | 启动时预开 fd，回调里 `sceIoLseek` | 返回 `0x80020324` |
| v21 | `sceIoLseek32` + 内核静态缓冲 | 卡死，无返回 |

结论：PSP 的 IoFileMgr 不允许这样重入。

## 可能的下一步

1. **绕过 IoFileMgr 直连记忆棒驱动**：`sctrlHENFindDriver("ms")` 后手工构造 `PspIoDrvFileArg`，
   直接调驱动的 `IoOpen/IoRead/IoLseek`，避开全局锁。（未验证）
2. **独立线程 + 共享缓冲**：回调只做请求排队，I/O 交给别的线程。（可能仍被全局锁挡住）
3. **放弃 UMD 直读**，走 ISO 方案（把 ISO 里重复的日文 CPK 与 `I020.DAT` 剔掉可压到约 700 MB）。

## 版权声明

本仓库**不包含任何游戏数据**。`tools/` 里的脚本都需要你自己拥有对应的正版 UMD / ISO 才能运行，
输出文件（`*.cpk`、`*.iso`、解包出的 EBOOT 等）都被 `.gitignore` 排除。
Persona 2: Innocent Sin 版权归 ATLUS 所有。
