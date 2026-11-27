#include "patch_types.h"

/* Compilation/linking sample only. No game hook calls this function. */
u32 PatchIdentity(u32 value)
{
    return value;
}
