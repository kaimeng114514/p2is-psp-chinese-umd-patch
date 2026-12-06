# 03 · 插件实验全记录（v1 → v21）

真机环境：PSP + **6.60 PRO-B10**，记忆棒 = 128 GB FAT32，UMD = 日版 ULJM-05759。
日志统一写 `ms0:/P2CN/p2cn.log`。

## 0. 基础事实（一开始不知道，踩出来的）

- 插件放 `E:\seplugins\p2cn.prx`，`GAME.TXT` 加 `ms0:/seplugins/p2cn.prx 1`
- PRO 是在 `_sceKernelStartModule` 里**先加载插件、再启动游戏模块**（见 `startmodule_patch.c`），
  所以插件跑在游戏 `module_start` 之前
- 本机内核地址：`sceIoOpen = 0x88052ED0`，`sceIoOpenAsync = 0x88052F58`，
  UMD 驱动 `PspIoDrv* = 0x88102684`，`IoDevctl = 0x880FB368`

## 1. 系统调用挂钩阶段（v1–v16，失败）

| 版本 | 做法 | 结果 |
|---|---|---|
| v1 | `sctrlHENPatchSyscall` 钩 `IoFileMgrForKernel::sceIoOpen` | 插件加载成功、日志显示 patched，但游戏一次都没进钩子 |
| v2 | 只 import 确认存在的符号 + 运行时解析 PatchSyscall | 同上 |
| v3 | 同时钩 user/kernel 两个库入口 | 两者解析到**同一地址** 0x88052ED0，仍无命中 |
| v5 | 内联钩子（改写函数入口 + 跳板） | 不崩，但只抓到内核态调用（插件加载），游戏用户态调用没有 |
| v6 | 扫内核内存找 syscall 表 | 找到疑似表但里面没有 sceIoOpen |
| v7 | 改游戏内存里的 `disc0:` 路径字符串 | 成功改掉 6 处，游戏照旧读光盘 → **这些字符串是死数据** |
| v8 | 加手柄函数钩子做探针 | 崩（跳板在 .bss） |
| v9 | 安全序言检查 | 仍崩 |
| v11 | 扫描内核里所有指向 sceIoOpen 的指针 | **找到掩码表** `0x8802AA74 → 0x08052ED0` |
| v12 | 改掩码表 + 内联钩子 | 崩（钩子递归） |
| v13 | 修递归 | 崩（日志也递归） |
| v14 | 日志走跳板 | 崩（跳板没刷 I-cache） |
| v15 | 刷 cache | 仍崩（跳板在 .bss 不可执行） |
| v16 | 跳板放 `.text` + 分步日志 | **全部步骤通过**（tramp 自测成功），但仍不抓用户态 open |

**结论**：PRO-B10 上用户态 `sceIoOpen` 的分发目标与我们拿到的内核导出地址不是一回事；
`disc0:` 的 ISO9660 解析在上层，游戏根本不经过我们钩的那个函数。此路不通。

## 2. UMD 驱动层阶段（v17–v21）

v17 起改用 `sctrlHENFindDriver("umd")` 接管驱动函数表（思路来自 umd-livepatch）。

| 版本 | 做法 | 结果 |
|---|---|---|
| v17 | 替换 `IoOpen`/`IoClose`/`IoDevctl`，靠文件名判断 | 驱动找到（0x88102684），但 `IoOpen` 从不触发 → 文件名方案无效 |
| v18 | 纯按 LBA 区间重定向 + 全量读日志 | **钩子生效**：日志记录 24 条目录读（lba=0x12）后，2739 次落在 CPK 区间；但每次 `rel=0` 且读失败，游戏卡死 |
| v19 | 记录失败详情 + 失败 20 次自卸载 | 卡死在第一次 ms0 读取（无返回） |
| v20 | module_start 预开 fd，回调只 lseek/read | `sctrlHENPatchSyscall`... 不，`sceIoLseek` 返回 `0x80020324` |
| v21 | `sceIoLseek32` + 内核静态缓冲 + memcpy | 卡死，连错误码都没有 |

### 关键日志摘录

v18（证明拦截层正确）：

```
=== P2CN patch v18 (lba range) ===
umd_drv=88102684
orig IoDevctl=880FB368
driver patched
READ lba=0x00000012
     off=0x00009000
     len=2048
...（重复 24 次）
REDIR-FAIL rel=0x00000000
...（2739 次）
```

v20（证明 fd 在该上下文不可用）：

```
=== P2CN patch v20 ===
cn_fd=04440D73
umd_drv=88102684
driver patched
first fail rel=0x00000800
  seek=80020324
  read=00000800
```

v21（证明连 lseek32 都不行）：

```
=== P2CN patch v21 ===
cn_fd=04407775
umd_drv=88102684
driver patched
（之后无输出，卡死）
```

## 3. 已排除的假设

- ~~PRO-B10 没有 `sctrlHENPatchSyscall`~~ → 有，插件能加载并且能调用
- ~~`sctrlHENPatchSyscall` 生效~~ → 没有可见效果（表里查不到目标地址）
- ~~游戏通过路径字符串打开 CPK~~ → 字符串是死数据
- ~~内联钩子对用户态无效~~ → 内联钩子本身有效（v16 跳板自测通过、能抓内核调用）
- ~~回调里重入 IoFileMgr 可行~~ → 三次实验全部死锁

## 4. 每次实验的代价

每次真机测试 = 用户拔 USB → 进游戏 → 退出 → 插 USB → 我读日志。
崩溃时需要长按电源关机。日志用「每行独立 open/write/close」才能在上一次崩溃中保住。
