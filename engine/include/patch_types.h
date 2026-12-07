#ifndef SHINING_SOUL_2_PATCH_TYPES_H
#define SHINING_SOUL_2_PATCH_TYPES_H

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef signed char s8;
typedef signed short s16;
typedef signed int s32;

_Static_assert(sizeof(u8) == 1, "u8 width");
_Static_assert(sizeof(u16) == 2, "u16 width");
_Static_assert(sizeof(u32) == 4, "u32 width");

#endif
