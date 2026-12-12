	.set noreorder

#include "pspimport.s"

	IMPORT_START "SystemCtrlForKernel",0x00090000
	IMPORT_FUNC  "SystemCtrlForKernel",0x1C90BECB,sctrlHENSetStartModuleHandler
	IMPORT_FUNC  "SystemCtrlForKernel",0x78E46415,sctrlHENFindDriver
	IMPORT_FUNC  "SystemCtrlForKernel",0x159AF5CC,sctrlHENFindFunction

	IMPORT_START "IoFileMgrForKernel",0x00090000
	IMPORT_FUNC  "IoFileMgrForKernel",0x109F50BC,sceIoOpen
	IMPORT_FUNC  "IoFileMgrForKernel",0x42EC03AC,sceIoWrite
	IMPORT_FUNC  "IoFileMgrForKernel",0x810C4BC3,sceIoClose
	IMPORT_FUNC  "IoFileMgrForKernel",0x6A638D83,sceIoRead
	IMPORT_FUNC  "IoFileMgrForKernel",0x27EB27B8,sceIoLseek

	IMPORT_START "UtilsForKernel",0x00090000
	IMPORT_FUNC  "UtilsForKernel",0x79D1C3FA,sceKernelDcacheWritebackAll
	IMPORT_FUNC  "UtilsForKernel",0x920F104A,sceKernelIcacheInvalidateAll

	IMPORT_START "SysMemForKernel",0x00090000
	IMPORT_FUNC  "SysMemForKernel",0x237DBD4F,sceKernelAllocPartitionMemory
	IMPORT_FUNC  "SysMemForKernel",0x9D9A5BA1,sceKernelGetBlockHeadAddr

	IMPORT_START "ThreadManForUser",0x00090000
	IMPORT_FUNC  "ThreadManForUser",0x293B45B8,sceKernelGetThreadId
	IMPORT_FUNC  "ThreadManForUser",0x369ED59D,sceKernelGetSystemTimeLow
	IMPORT_FUNC  "ThreadManForUser",0x446D8DE6,sceKernelCreateThread
	IMPORT_FUNC  "ThreadManForUser",0xF475845D,sceKernelStartThread
	IMPORT_FUNC  "ThreadManForUser",0xCEADEB47,sceKernelDelayThread
