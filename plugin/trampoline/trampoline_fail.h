/* auto-generated from trampoline_fail.S */
#ifndef P2CN_TRAMPOLINE_H
#define P2CN_TRAMPOLINE_H

#define TRAMP_SIZE 32
#define TRAMP_OFF_PATH_HI 0
#define TRAMP_OFF_PATH_LO 4
#define TRAMP_OFF_STUB_HI 8
#define TRAMP_OFF_STUB_LO 12
#define TRAMP_OFF_CALLS_HI 0
#define TRAMP_OFF_CALLS_LO 4
#define TRAMP_OFF_LPATH_HI 24
#define TRAMP_OFF_LPATH_LO 28
#define TRAMP_OFF_REDIR_HI 32
#define TRAMP_OFF_REDIR_LO 36

static const unsigned char tramp_blob[TRAMP_SIZE] = {
	0x00, 0x00, 0x0c, 0x3c, 0x00, 0x00, 0x8c, 0x35, 0x00, 0x00, 0x8d, 0x8d,
	0x01, 0x00, 0xad, 0x25, 0x00, 0x00, 0x8d, 0xad, 0xff, 0xff, 0x02, 0x24,
	0x08, 0x00, 0xe0, 0x03, 0x00, 0x00, 0x00, 0x00,
};

#endif
