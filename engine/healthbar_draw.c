#include "patch_types.h"
#include "healthbar_tiles.h"
#ifdef SOUL_ACCESSORY_ENABLED
#include "soul_accessory.h"
#endif

/* Verified AU2J PGCG native layout. See docs/implementation-handoff.md. */
#define WORD(address) (*(volatile u32 *)(address))
#define HALF(address) (*(volatile u16 *)(address))
#define ENEMY_POOL 0x030057B4u
#define ENEMY_MASK 0x030057BCu
#define ENEMY_STRIDE 0x454u
#define OAM_BASE 0x030013D0u
#define OAM_COUNT 0x03002954u
#define TILE_CURSOR 0x03002958u
#define OBJ_VRAM_BASE 0x0300295Cu
#define COPY_COUNT 0x030023F8u

extern void NativeQueueCopy(const void *source, void *destination, u32 bytes);
extern u32 NativeWorldToScene(s16 x, s16 y, s16 *screen_x, s16 *screen_y);

static u16 actor_half(u32 actor, u32 offset)
{
    return HALF(actor + offset);
}

/* Bounded integer division avoids introducing an unpinned runtime library. */
static u32 fill_width(u32 current, u32 maximum)
{
    u32 scaled;
    u32 width = 0;
    if (current > maximum)
        current = maximum;
    scaled = current * 24u;
    while (width < 24u && scaled >= maximum) {
        scaled -= maximum;
        ++width;
    }
    return width ? width : 1u;
}

static void draw_bar(s32 x, s32 y, u32 width)
{
    u32 count = WORD(OAM_COUNT);
    u32 tile = WORD(TILE_CURSOR);
    u32 base = WORD(OBJ_VRAM_BASE);
    u32 destination;
    volatile u16 *object;

    if (x < 0 || x > 208 || y < 0 || y > 152 || width > 24u)
        return;
    if (count >= 128u || tile > 1020u || WORD(COPY_COUNT) >= 400u)
        return;
    if (base != 0x06010000u)
        return;
    destination = base + tile * 32u;
    if (destination > 0x06017F80u)
        return;

    NativeQueueCopy(healthbar_tiles[width], (void *)destination, 128u);
    object = (volatile u16 *)(OAM_BASE + count * 8u);
    object[0] = (u16)y | 0x4000u;          /* Horizontal, 4 bpp, normal OBJ. */
    object[1] = (u16)x | 0x4000u;          /* Size 1: 32 by 8 pixels. */
    object[2] = (u16)tile | 0x8000u;       /* Priority 0, native palette 8. */
    /* object[3] belongs to the game's affine matrices; do not alter it. */
    WORD(OAM_COUNT) = count + 1u;
    WORD(TILE_CURSOR) = tile + 4u;
}

void HealthbarDraw(void)
{
#ifdef SOUL_ACCESSORY_ENABLED
    SoulAccessoryClearSoulHud();
    SoulAccessoryMatchSlotArt();
#endif
    u32 pool = WORD(ENEMY_POOL);
    u32 mask = WORD(ENEMY_MASK);
    u32 slot;

    if ((WORD(0x03003518u) & 0x2Cu) || !mask || (pool & 3u) || pool < 0x02000000u ||
        pool > 0x02040000u - 5u * ENEMY_STRIDE)
        return;
    /* This prototype borrows initialized native colors and changes no palette.
     * Skip safely when another scene has replaced those colors. */
    if (HALF(0x05000306u) != 0x1F64u || HALF(0x0500030Eu) != 0x14A5u)
        return;

    for (slot = 0; slot < 5u; ++slot) {
        u32 actor;
        u32 current;
        u32 maximum;
        s16 screen_x;
        s16 screen_y;
        s32 world_x;
        s32 world_y;
        if (!(mask & (1u << slot)))
            continue;
        actor = pool + slot * ENEMY_STRIDE;
        current = actor_half(actor, 0x5Cu);
        maximum = actor_half(actor, 0x1D6u);
        if (!current || !maximum || current > 0x7FFFu || maximum > 0x7FFFu ||
            actor_half(actor, 0xCu) == 11u || (actor_half(actor, 0x7Au) & 1u) ||
            *(volatile s8 *)(actor + 0x1DCu) != 2)
            continue;
        world_x = (s32)WORD(actor + 0x14u) >> 8;
        world_y = (s32)WORD(actor + 0x18u) >> 8;
        NativeWorldToScene((s16)world_x, (s16)world_y, &screen_x, &screen_y);
        draw_bar((s32)screen_x - 16, (s32)screen_y - 24,
                 fill_width(current, maximum));
    }
}
