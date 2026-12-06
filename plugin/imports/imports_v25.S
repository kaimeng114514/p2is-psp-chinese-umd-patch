	.set noreorder

#include "pspimport.s"

	IMPORT_START "SystemCtrlForKernel",0x00090000
	IMPORT_FUNC  "SystemCtrlForKernel",0x159AF5CC,sctrlHENFindFunction
	IMPORT_FUNC  "SystemCtrlForKernel",0x78E46415,sctrlHENFindDriver

	IMPORT_START "IoFileMgrForKernel",0x00090000
	IMPORT_FUNC  "IoFileMgrForKernel",0x109F50BC,sceIoOpen
	IMPORT_FUNC  "IoFileMgrForKernel",0x42EC03AC,sceIoWrite
	IMPORT_FUNC  "IoFileMgrForKernel",0x810C4BC3,sceIoClose
	IMPORT_FUNC  "IoFileMgrForKernel",0x6A638D83,sceIoRead
	IMPORT_FUNC  "IoFileMgrForKernel",0x27EB27B8,sceIoLseek

	IMPORT_START "UtilsForKernel",0x00090000
	IMPORT_FUNC  "UtilsForKernel",0x79D1C3FA,sceKernelDcacheWritebackAll
	IMPORT_FUNC  "UtilsForKernel",0x920F104A,sceKernelIcacheInvalidateAll

	IMPORT_START "ThreadManForKernel",0x00090000
	IMPORT_FUNC  "ThreadManForKernel",0x446D8DE6,sceKernelCreateThread
	IMPORT_FUNC  "ThreadManForKernel",0xF475845D,sceKernelStartThread
	IMPORT_FUNC  "ThreadManForKernel",0xD6DA4BA1,sceKernelCreateSema
	IMPORT_FUNC  "ThreadManForKernel",0x4E3A1105,sceKernelWaitSema
	IMPORT_FUNC  "ThreadManForKernel",0x3F53E640,sceKernelSignalSema
