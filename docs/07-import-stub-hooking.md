# 07 · 导入桩钩子（v27–v36）与 PRO-B10 的天花板

## 1. 思路来源

ARK-4 的 `sctrlHookImportByNID()` 能把插件的内核函数变成**用户可调用的 syscall**，
再改写目标模块的导入桩。我们想在 PRO-B10 上复现同一套机制，因为它的钩子运行在
**游戏自己的线程上下文**里——完全避开前 26 版撞上的"驱动回调里不能做 I/O"的死锁。

需要的三样东西，PRO-B10 都有：

| 能力 | PRO-B10 上的来源 |
|---|---|
| 找导入桩 | `sceKernelGetModuleIdList` + `sceKernelFindModuleByUID`，解析 `stub_top` / `stub_size` |
| 函数 → syscall 号 | `InterruptManagerForKernel::sceKernelQuerySystemCall`（NID `0x8B61808B`） |
| 改写导入桩 | 纯内存写 `jr $ra; syscall N` |

模块控制块用 M33/PRO 的 `SceModule2` 布局（`stub_top` 在 0x48、`stub_size` 在 0x4C）。

## 2. 已确认的事实

### 2.1 模块时序

插件加载时（`module_start`）内存里已有 **50 个系统模块**，但**游戏主模块还没有**。
游戏主模块 `pspsys` 随后通过 `sceKernelStartModule` 启动，**会**触发
`sctrlHENSetStartModuleHandler` 注册的回调——这时补桩是及时的。

这意味着 **v7 的旧结论需要修正**：游戏模块的启动在插件之后，
但游戏会在这之前先打开 CPK（文件句柄在插件加载时已存在）。

### 2.2 导入桩格式

`v34` 打印出 `pspsys` 的 `sceIoOpen` 桩原始内容：

```
orig0=03E00008     jr $ra
orig1=00084C8C     syscall 0x2132
```

改成我们自己的号：

```
new0=03E00008
new1=0009100C     syscall 0x2440   (0x0000000C | (0x2440 << 6))
```

格式正确，改写成功。

### 2.3 关键矛盾：导出属性

| 导出属性 | `sceKernelQuerySystemCall` | 实际效果 |
|---|---|---|
| `0x4001`（用户态） | 返回合法编号（如 `0x25A4`） | **游戏调用时崩溃** |
| `0x0001`（内核态） | 返回 `-1` | 无法分配 syscall |

`0x4001` 崩溃的原因：PRO-B10 很可能按**用户态上下文**进入该 syscall
（K1=0），而我们的插件代码在 0x88xxxxxx 内核区，直接取指就异常。

### 2.4 另一个发现

- `sceIoRead` 的桩**确实被执行**（v35 补了 `sceIoRead` 后游戏立刻崩，说明调用发生了）。
- `sceIoOpen` 的桩在游戏启动后**不再被执行**（补它游戏照常运行）——
  印证了 CPK 句柄在插件加载前就已打开。

## 3. 结论

**PRO-B10 不支持"把插件函数注册为用户可调用的 syscall"**：

- 用户属性 → 分配成功但上下文错，崩溃
- 内核属性 → 分配失败

这是 PRO-B10 与 ARK-4 的真实差距。ARK-4 的 `sctrlHookImportByNID` 源码里专门处理了
`(stub & 0x80000000) == 0 && (func & 0x80000000) != 0` 这种情况，说明作者遇到过同样的问题。

## 4. 还能走的路

1. **装 ARK-4**（安装包 `ARK4.zip`，40 MB，已下载）。ARK 的 syscall 转换是专门实现的，
   v27 就是为它写的，装好后可直接测。风险：PSP 3000 写 flash0，且没有 PRO 回滚包。
2. **把钩子搬到用户空间**：分配一块用户内存，写一段位置无关的 MIPS 代码，
   在用户态完成路径替换，再用原有的桩（复制一份到那块内存）调用真实函数。
   不依赖 syscall 转换，但要写汇编，工作量大。
3. **接受 ISO 方案**。

## 5. 版本索引

| 版本 | 关键点 |
|---|---|
| v27 | ARK-4 版（`sctrlHookImportByNID`），带导出表，未在 ARK 上测 |
| v28 | PRO 版导入桩钩子，运行时解析 QuerySystemCall → 失败 |
| v29 | 改用 `InterruptManagerForKernel::sceKernelQuerySystemCall` + 用户导出 → 拿到 syscall 号 |
| v30 | 记录所有模块的 stub 信息，定位时序 |
| v31 | 回溯扫描已加载模块 |
| v32/v33 | 轮询等待游戏模块 + 精简日志 |
| v34 | 打印桩的原始指令，确认格式 |
| v35 | 改钩 `sceIoRead`，按文件大小认 CPK 句柄 → **崩** |
| v36 | 内核导出属性重试 → `QuerySystemCall` 返回 -1 |
