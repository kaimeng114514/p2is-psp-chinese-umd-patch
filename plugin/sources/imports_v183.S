	.set noreorder

#include "pspimport.s"

	IMPORT_START "SystemCtrlForKernel",0x00090000
	IMPORT_FUNC  "SystemCtrlForKernel",0x1C90BECB,sctrlHENSetStartModuleHandler
	IMPORT_FUNC  "SystemCtrlForKernel",0x5E2D50F9,sctrlHENFindFunction

	IMPORT_START "IoFileMgrForKernel",0x00090000
	IMPORT_FUNC  "IoFileMgrForKernel",0x109F50BC,sceIoOpen
	IMPORT_FUNC  "IoFileMgrForKernel",0x42EC03AC,sceIoWrite
	IMPORT_FUNC  "IoFileMgrForKernel",0x810C4BC3,sceIoClose

	IMPORT_START "Kernel_Library",0x00090000
	IMPORT_FUNC  "Kernel_Library",0x092968F4,pspSdkSetK1
	IMPORT_FUNC  "Kernel_Library",0x044ACA56,sceKernelFindModuleByName

	IMPORT_START "UtilsForKernel",0x00090000
	IMPORT_FUNC  "UtilsForKernel",0x79D1C3FA,sceKernelDcacheWritebackAll
	IMPORT_FUNC  "UtilsForKernel",0x920F104A,sceKernelIcacheInvalidateAll

	IMPORT_START "SysMemForKernel",0x00090000
	IMPORT_FUNC  "SysMemForKernel",0x237DBD4F,sceKernelAllocPartitionMemory
	IMPORT_FUNC  "SysMemForKernel",0x9D9A5BA1,sceKernelGetBlockHeadAddr
