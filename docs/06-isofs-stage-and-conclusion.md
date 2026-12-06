# 06 · isofs 阶段（v22–v26）与最终结论

## 1. 换了个正确的驱动

v17 钩的 `umd` 驱动其实是**块设备层**（只收到裸扇区读请求，看不到文件名）。
真正解析 `disc0:` 路径的是 **`isofs` 驱动**（本机 `PspIoDrv* = 0x8810D15C`，
`IoOpen = 0x88109B34`，`IoRead = 0x88109E1C`）。

## 2. 逐版结果

| 版本 | 做法 | 结果 |
|---|---|---|
| v22 | 直接调 `ms` 驱动 `IoOpen`（自造 `PspIoDrvFileArg`） | 崩 |
| v23 | 改找 `fatms`（返回的仍是同一驱动 `0x88167774`）+ 补 `SceIoCwd` | 仍崩：驱动内部挂载状态在 `PspIoDrvArg.arg` 里，伪造不出来 |
| v24 | 钩 `isofs` 的 `IoOpen/IoRead/IoLseek/IoClose` | **成功拿到真实文件名**，`cnfd` 也打开了；但 CPK 被打开 **1601 次**后崩 |
| v25 | 回调里不碰 IoFileMgr，I/O 交给工作线程 | `sceKernelCreateThread` 直接崩 |
| v26 | 预开 fd，回调里直接 `sceIoLseek`/`sceIoRead`，回调内不写日志 | 打完补丁就崩（日志停在 `isofs patched`） |

### v24 关键日志

```
isofs
  drv=8810D15C
orig IoOpen=88109B34
orig IoRead=88109E1C
fs driver patched
IoOpen ret=00000000
/PSP_GAME/SYSDIR/EBOOT.BIN
IoOpen ret=00000000
/PSP_GAME/SYSDIR/OPNSSMP.BIN
IoOpen ret=00000000
/PSP_GAME/USRDIR/pack/P2PT_ALL.cpk
CPK tracked, cnfd=00CA721D
...（同一路径重复 1601 次，最后一次之后崩溃）
```

**原因**：v24 在 `IoOpen` 回调里用 `sceIoOpen` 写日志，破坏了 IoFileMgr 为外层 open
准备的 IO 上下文。外层 open 虽然返回成功，但句柄是坏的，游戏于是不停重试直到崩溃。

## 3. 最终结论

在 6.60 PRO-B10 上，**任何从设备驱动回调里发起的 IoFileMgr 调用都会损坏状态或死锁**：

| 层次 | 实验 | 结果 |
|---|---|---|
| 块设备（umd 驱动） | v19 回调里 `sceIoOpen` | 死锁 |
| 块设备 | v20 预开 fd + `sceIoLseek` | 返回 `0x80020324` |
| 块设备 | v21 `sceIoLseek32` + 内核缓冲 | 死锁 |
| 文件系统（isofs 驱动） | v24 回调里 `sceIoOpen` | IO 上下文损坏 → 1601 次重试 |
| 文件系统 | v26 预开 fd + 回调里 `sceIoLseek`/`sceIoRead` | 崩溃 |
| 绕过 IoFileMgr | v22/v23 直调记忆棒驱动 | 崩溃（无法复现内核挂载状态） |
| 换线程做 I/O | v25 `sceKernelCreateThread` | 崩溃 |

要绕过这个限制，只剩"完全不依赖运行时文件 I/O"的方案，
例如把 242 MB 的数据预先映射进内存 —— 在 32 MB 内存的 PSP 上不可行。

## 4. 如果以后要继续

优先级从高到低：

1. **在 ARK-4 上重试**。`umd-livepatch` 是 ARK-4 模块，作者可能已经解决了同样的 I/O 问题；
   ARK-4 的 `SystemCtrl` 与 PRO 不同，可能有可用的驱动级 API。
2. **用 psplink / PPSSPP 调试**。本项目全靠"写日志—崩溃—读日志"循环，
   一次迭代 5–10 分钟。接上 psplink 或 PPSSPP 的调试器可以直接看到异常地址。
   （本次 23 次真机测试里至少 12 次是崩溃，靠日志定位效率很低。）
3. **复现内核的挂载结构**。若能拿到 `ms0:` 设备真实的 `PspIoDrvArg`（例如从
   `sceIoOpen` 的 fd 反查内核的 fd 表），v22 的直调方案就可能成立。
4. **换思路：不做运行时重定向**。把汉化版重新打包成一个"精简 ISO"（剔除重复的日文 CPK
   与 `I020.DAT`，约 700 MB），仍然用 ISO 方案。这是唯一 100% 可行的路径。

## 5. 本项目真正的产出

- 汉化补丁构成的完整逆向（`docs/01`）
- PSP I/O 分层的实测结论（`docs/02`、本文）
- 一套不需要 devkitPro 的 PSP kernel PRX 构建方法（`docs/05`）
- 26 版插件源码与实验日志，包含所有踩过的坑（`plugin/`、`docs/03`）
