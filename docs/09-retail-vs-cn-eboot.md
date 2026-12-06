# 09 · 正版 EBOOT 与汉化 EBOOT 的差异（v44–v47）

## 1. 确认 CFW 状态（v44/v45）

用插件遍历所有已加载模块的导出表，结果：

```
EXPORTER SystemControl
  nid=F988C1DC -> 0x8806AC2C   sctrlHENPatchSyscall
  nid=1C90BECB -> 0x8806ABF8   sctrlHENSetStartModuleHandler
  nid=56CEAF00 -> 0x8806D874   sctrlKernelQuerySystemCall
```

**没有 `72F47790`（`sctrlHookImportByNID`）**，证明系统运行的是 PRO-B10 而不是 ARK-4。

同时纠正了一个长期错误：CFW 的模块名是 **`SystemControl`**，不是 `systemctrl`。
之前 `sctrlHENFindFunction` 全返回 0 就是因为模块名猜错。

另外确认机器上装了 **Infinity 2.0**（模块表中有 `InfinityControl`），
这是 PRO 能永久生效、而 ARK Loader 装不上的原因。

## 2. ARK-4 的真正状态

- `ARK Loader` 执行成功：内核漏洞提权 → 写 14 个模块到 flash0 → "Preparing reboot / Running VSH"
- 但重启由 **Infinity** 引导，加载的仍是 PRO 的模块，ARK 的 `ark_*.prx` 闲置
- 要让 ARK 接管必须装 cIPL，而 `ARK_cIPL` 安装器自己拒绝：
  `ERROR: installing cIPL over Infinity is risky, make sure you install DC-ARK first!`
- DC-ARK 在 PSP 3000 上需要 Pandora 电池或 Baryon Sweeper 才能启动——都没有

**结论：PSP 3000 + Infinity + 无硬件恢复手段 = ARK 路线闭环，无法继续。**

## 3. 内存 dump（v46/v47）

插件在游戏加载后把 `0x08800000` 起 20 MB 用户内存写盘（`ms0:/P2CN/memdump.bin`）。
这是正版 EBOOT 解密、重定位后的真实镜像。

与汉化 EBOOT（PSN 版 NPJH50329 的 ELF）对比：

| 位置 | 结果 |
|---|---|
| VMA 0x100（入口） | 61/64 字节相同 |
| VMA 0x1000 起 4 KB | 3433/4096 字节相同（83.8%） |
| VMA 0x10000 之后 | 迅速分化 |
| 汉化 EBOOT 的代码片段在内存中搜索 | **完全找不到** |

**两个 EBOOT 是同一游戏的不同编译版本**（UMD 版 v1.01 vs PSN 下载版），
代码相似度约 84%，但关键函数已经被重新编译/改动。

## 4. 汉化补丁的钩子点

汉化 EBOOT 在 VMA `0x0D4DF8`（运行时 `0x088D4DF8`）插入跳转：

```
0x088d8df8: j 0x00000000      ; 由 .rel.p2linda.hook 重定位到 .p2linda.text
0x088d8dfc: sw r4,4(r14)      ; 延迟槽（原指令保留）
0x088d8e00: lhu r2,0(r5)      ; 字形索引循环
0x088d8e04: beq r2,r24, ...
0x088d8e0c: addiu r6,r6,1
0x088d8e10: bne r6,r3, ...
```

这是**文本/字形渲染循环**中间的一条跳转，进入 `抗寄存器保存式` 的钩子：

```
addiu r3,r0,0x67F        ; 比较 ID
lui   r3,0x0880 / ori 0x0080
lui   r3,0x0A00          ; 指针范围检查（用户内存）
addiu r29,r29,-128       ; 保存全部寄存器
```

注入的代码本身只依赖通用地址范围（0x08800080 / 0x0A000000），**不含版本相关的绝对地址**，
理论上可移植。

## 5. 迁移障碍

在正版内存中搜索钩子周围的指令序列：

| 指令 | 在正版内存中出现次数 |
|---|---|
| `beq r2,r24` (1058006f) | 0 |
| `bne r6,r3,-5` (14c3fffb) | 0 |
| `addiu r6,r6,1` (24c60001) | 0 |
| `addiu r5,r5,4` (24a50004) | 0 |

**汉化版对应的渲染循环在正版中不存在**（至少不是同样的指令序列）。

要移植必须：
1. 反编译汉化版的这个钩子，弄清它具体拦截什么（文本解码？字形查找？）
2. 在正版（不同编译版本）中找到对应的渲染函数
3. 针对正版重新推导注入点与必要的适配

这不是"改个地址"的工作量，而是**为另一个编译版本重新做一遍汉化补丁的代码部分**。

## 6. 尚未尝试的最后一条路：用户态跳板

数据面（CPK 重定向）仍有一个未验证的方案：
把游戏模块的 `sceIoOpen` 导入桩直接跳到**用户内存里的一段 MIPS 代码**，
由它替换路径后调用原始桩。这条路径不受"插件函数不能进 syscall 表"的限制。

但即使数据面成功，没有代码面（字库注入），游戏只会显示乱码/空白——
所以这条路的瓶颈在代码面，而代码面就是上面第 5 节的移植问题。

## 7. 结论

| 层级 | 状态 |
|---|---|
| 数据重定向（用户态跳板） | 未实现，技术可行，工作量中等 |
| 字库注入（正版适配） | **需要为不同编译版本重做逆向**，工作量极大 |
| 整体 | 本会话无法完成 |
