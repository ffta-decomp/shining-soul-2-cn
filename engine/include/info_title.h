#ifndef SS2_INFO_TITLE_H
#define SS2_INFO_TITLE_H
#include "patch_types.h"
#define TITLE_INFO_SIGNATURE 0x31464E49u
/* Returns one when native input must be skipped for this frame. */
u32 TitleInfoInput(u32 started);
void TitleInfoDraw(void);
#endif
