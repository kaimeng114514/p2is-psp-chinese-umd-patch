# 02 · PSP I/O 分层与 UMD 驱动拦截

## 1. 分层

```
用户态游戏
   │ sceIoOpen("disc0:/PSP_GAME/USRDIR/pack/P2PT_ALL.cpk")
   ▼
IoFileMgr (IoFileMgrForUser / IoFileMgrForKernel)
   │  设备分发：disc0: / umd0: / ms0: / flash0: ...
   ▼
UMD/ISO9660 驱动 (sctrlHENFindDriver("umd"))
   │  解析 ISO9660 目录，把文件读写换算成扇区读写
   │  devctl cmd: 0x01F200A1 READ_SECTORS / 0x01E380C0 READ_GENERAL / 0x01F200A2 READ_CACHE
   ▼
UMD 硬件
```

关键结论（实测得出）：

- 游戏打开 `disc0:` 文件**不经过** UMD 驱动自己的 `IoOpen`。ISO9660 解析在上层，
  驱动层只看到裸扇区读请求。
- 因此按文件名重定向不可行，只能按**绝对扇区地址**重定向。

## 2. devctl 读参数结构（lp_UmdLba）

```c
typedef struct {
    int unknown1;          // 0
    int cmd;               // 4
    int lba_top;           // 8   起始 LBA
    int lba_size;          // 12  扇区数
    int byte_size_total;   // 16
    int byte_size_centre;  // 20
    int byte_size_start;   // 24  起始扇区内的字节偏移
    int byte_size_last;    // 28
} lp_UmdLba;
```

偏移换算（来自 umd-livepatch，实测正确）：

```c
if (!p->byte_size_start)
    off = p->lba_top * 2048;
else if (p->byte_size_centre)
    off = p->lba_top * 2048 - p->byte_size_start + 2048;
else if (!p->byte_size_last)
    off = p->lba_top * 2048 + p->byte_size_start;
else
    off = p->lba_top * 2048 - p->byte_size_start + 2048;
```

实测：`lba=0x12` → `off=0x9000` ✓。

## 3. 驱动函数表接管

```c
PspIoDrv *umd = sctrlHENFindDriver("umd");   // SystemCtrlForKernel 0x78E46415
static PspIoDrvFuncs orig = *umd->funcs;

umd->funcs->IoOpen   = h_IoOpen;    // 一般不会触发
umd->funcs->IoClose  = h_IoClose;
umd->funcs->IoDevctl = h_IoDevctl;  // 真正的拦截点
```

`PspIoDrvFuncs` 定义见 `pspsdk/src/kernel/pspiofilemgr_kernel.h`。
注意替换后要 `sceKernelDcacheWritebackAll()` + `sceKernelIcacheInvalidateAll()`。

## 4. 目标区间

汉化 CPK 需要替换的光盘区间：

```
CPK_BASE_OFF = 0x21EE0000      (LBA 0x43DC0)
CPK_UMD_SIZE = 0x0EE454B0      (249,856,176，原盘 extent)
CN_CPK_SIZE  = 0x0F1E0BB0      (253,613,232，汉化 CPK 实际大小)
```

因为汉化 CPK 比原盘 extent 大 3.76 MB，且尾部是 `CpkEtocInfo`（不可截断），
所以重定向必须允许服务超出 extent 的偏移 —— 也就是**不能靠光盘范围判断属于哪个文件**，
理想做法是跟踪打开的文件句柄，但驱动层拿不到文件名（见下）。

## 5. 卡点：回调里不能重入 IoFileMgr

在 `h_IoDevctl` 里读 `ms0:` 文件会死锁：

| 版本 | 做法 | 结果 |
|---|---|---|
| v19 | 回调里 `sceIoOpen` + 读 | 卡死，无错误码返回 |
| v20 | module_start 预开 fd，回调里 `sceIoLseek` | `0x80020324`（fd 在该上下文不可用） |
| v21 | `sceIoLseek32` + 16KB 内核静态缓冲 + memcpy | 卡死，无返回 |

说明 PSP 的 IoFileMgr 在设备驱动回调上下文里不可重入。

## 6. 参考项目

- **Thesola10/umd-livepatch** — "(WIP) ARK-4 module to apply a patch to a physical UMD in real-time"
  正是本项目的思路来源：接管 UMD 驱动、按扇区重定向。它自带 UMDiff 差分格式与 `umdiff` 工具。
  注意其 `patch.c` 还是空的（WIP），所以它也没有真正解决"回调内读文件"这一步。
- **codestation/mhpatch**（已删库）— 怪物猎人 P3 汉化插件的原型，插件层文件重定向。
- **EVA-zh-Hans/nge_2_re** — 现代 PSP 汉化插件，做的是内存指令重定向 + 字符串覆写。

## 7. 可能的绕法（未验证）

1. **直连记忆棒驱动**：`sctrlHENFindDriver("ms")`（或 `"fatms"`）拿到驱动函数表，
   在回调里直接调 `IoOpen/IoRead/IoLseek`，不经过 IoFileMgr 全局锁。
   需要手工构造 `PspIoDrvFileArg`。
2. **独立线程 + 共享缓冲**：回调只投递请求并等信号量，I/O 由 module_start 创建的线程做。
   风险：如果卡的是 IoFileMgr 全局锁，工作线程同样被挡。
3. **放弃扇区层，回到文件层**：需要一个能在文件层拿到文件名的钩子
   （isofs 上层），目前没找到可用的注入点。
