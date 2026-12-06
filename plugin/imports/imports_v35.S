	.set noreorder

#include "pspimport.s"

	IMPORT_START "SystemCtrlForKernel",0x00090000
	IMPORT_FUNC  "SystemCtrlForKernel",0x159AF5CC,sctrlHENFindFunction
	IMPORT_FUNC  "SystemCtrlForKernel",0x1C90BECB,sctrlHENSetStartModuleHandler

	IMPORT_START "InterruptManagerForKernel",0x00090000
	IMPORT_FUNC  "InterruptManagerForKernel",0x8B61808B,sceKernelQuerySystemCall

	IMPORT_START "ModuleMgrForKernel",0x00090000
	IMPORT_FUNC  "ModuleMgrForKernel",0x644395E2,sceKernelGetModuleIdList

	IMPORT_START "LoadCoreForKernel",0x00090000
	IMPORT_FUNC  "LoadCoreForKernel",0xCCE4A157,sceKernelFindModuleByUID

	IMPORT_START "ThreadManForKernel",0x00090000
	IMPORT_FUNC  "ThreadManForKernel",0xCEADEB47,sceKernelDelayThread

	IMPORT_START "IoFileMgrForKernel",0x00090000
	IMPORT_FUNC  "IoFileMgrForKernel",0x109F50BC,sceIoOpen
	IMPORT_FUNC  "IoFileMgrForKernel",0x6A638D83,sceIoRead
	IMPORT_FUNC  "IoFileMgrForKernel",0x42EC03AC,sceIoWrite
	IMPORT_FUNC  "IoFileMgrForKernel",0x810C4BC3,sceIoClose
	IMPORT_FUNC  "IoFileMgrForKernel",0x27EB27B8,sceIoLseek

	IMPORT_START "UtilsForKernel",0x00090000
	IMPORT_FUNC  "UtilsForKernel",0x79D1C3FA,sceKernelDcacheWritebackAll
	IMPORT_FUNC  "UtilsForKernel",0x920F104A,sceKernelIcacheInvalidateAll
