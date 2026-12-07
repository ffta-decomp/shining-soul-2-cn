#include "patch_types.h"
#include "healthbar_tiles.h"
#ifdef BOSS_HEALTHBAR_ENABLED
#include "boss_healthbar_tiles.h"
#endif
#ifdef SS2_AU2P_BOSS_CAPTION
extern const unsigned char boss_caption_tiles[512];
#endif
#ifdef SOUL_ACCESSORY_ENABLED
#include "soul_accessory.h"
#endif

/* Keep region bindings with their independently verified actor layouts. */
#define WORD(address) (*(volatile u32 *)(address))
#define HALF(address) (*(volatile u16 *)(address))
#ifdef SS2_AU2P_HEALTHBAR
#define ENEMY_POOL 0x030056F4u
#define ENEMY_MASK 0x030056FCu
#define ENEMY_STRIDE 0x2E0u
#define OAM_BASE 0x03001330u
#define OAM_COUNT 0x030028B4u
#define TILE_CURSOR 0x030028B8u
#define OBJ_VRAM_BASE 0x030028BCu
#define COPY_COUNT 0x03002358u
#define SCENE_FLAGS 0x03003478u
#else
#define ENEMY_POOL 0x030057B4u
#define ENEMY_MASK 0x030057BCu
#define ENEMY_STRIDE 0x454u
#define OAM_BASE 0x030013D0u
#define OAM_COUNT 0x03002954u
#define TILE_CURSOR 0x03002958u
#define OBJ_VRAM_BASE 0x0300295Cu
#define COPY_COUNT 0x030023F8u
#define SCENE_FLAGS 0x03003518u
#endif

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

#ifdef BOSS_HEALTHBAR_ENABLED
#ifdef SS2_AU2P_HEALTHBAR
#define BOSS_MAP 0x030031FCu
#define BOSS_AREA 0x03003200u
#define BOSS_FINALIZER_SLOT 0x03004244u
#define BOSS_FINALIZER 0x08099721u
#define BOSS_WORLD 0x03005CF4u
#define BOSS_MENU 0x03006440u
#define BOSS_PORTRAIT_TOP 0x08C30734u
#define BOSS_PORTRAIT_BOTTOM 0x08C307B4u
#define BOSS_PORTRAIT_PALETTE 0x08C34234u
#else
#define BOSS_MAP 0x0300329Cu
#define BOSS_AREA 0x030032A0u
#define BOSS_FINALIZER_SLOT 0x03004304u
#define BOSS_FINALIZER 0x08099B65u
#define BOSS_WORLD 0x03005DB4u
#define BOSS_MENU 0x03006500u
#define BOSS_PORTRAIT_TOP 0x08BFB5C4u
#define BOSS_PORTRAIT_BOTTOM 0x08BFB644u
#define BOSS_PORTRAIT_PALETTE 0x08BFF0C4u
#endif

static u32 is_first_boss(u32 slot)
{
    /* The battle task's resume PC moves. Its finalizer stays in slot +24. */
    return HALF(BOSS_MAP) == 1u && HALF(BOSS_AREA) == 7u &&
           WORD(BOSS_FINALIZER_SLOT + slot * 0x28u) == BOSS_FINALIZER;
}

static u32 portrait_palette_ready(void)
{
    const volatile u16 *active = (const volatile u16 *)0x050003E0u;
    const u16 *native = (const u16 *)BOSS_PORTRAIT_PALETTE;
    u32 index;

    /* The introduction loads this palette. Color zero is transparent. */
    for (index = 1u; index < 16u; ++index) {
        if (active[index] != native[index])
            return 0;
    }
    return 1;
}

static u32 boss_fill_width(u32 current, u32 maximum)
{
    /* Highest filled width whose threshold fits the live HP, in seven steps. */
    u32 scaled = (current < maximum ? current : maximum) * 124u;
    u32 width = 0;
    u32 step;
    for (step = 64u; step; step >>= 1) {
        if ((width + step) * maximum <= scaled)
            width += step;
    }
    return width ? width : 1u;
}

static void draw_boss_bar(u32 current, u32 maximum)
{
    static const u8 segment_capacity[] = {30u, 32u, 32u, 30u};
    static const u8 segment_style[] = {0u, 1u, 1u, 2u};
    u32 world = WORD(BOSS_WORLD);
    u32 count = WORD(OAM_COUNT);
    u32 tile = WORD(TILE_CURSOR);
    u32 queued = WORD(COPY_COUNT);
    u32 width;
    u32 x = 56u;
    u32 segment;
    u32 objects_used;
    volatile u16 *object = (volatile u16 *)(OAM_BASE + count * 8u);

    if (world < 0x02000000u || world > 0x02040000u - 0x12u || (world & 3u) ||
        !(HALF(world + 4u) & 0x20u) || (WORD(SCENE_FLAGS) & 0xC00u) ||
        WORD(BOSS_MENU) || (HALF(0x04000000u) & 0x10C7u) != 0x1040u)
        return;
    if (count > 124u || tile > 1008u || queued > 396u ||
        WORD(OBJ_VRAM_BASE) != 0x06010000u ||
        HALF(0x0500030Cu) != 0x677Fu || HALF(0x05000312u) != 0x38BFu ||
        HALF(0x05000314u) != 0x0015u)
        return;

    if (count <= 123u && tile <= 1004u && queued <= 394u && portrait_palette_ready()) {
        /* Center two columns by two rows of the original dialogue portrait. */
        NativeQueueCopy((const void *)BOSS_PORTRAIT_TOP, (void *)(0x06010000u + tile * 32u), 64u);
        NativeQueueCopy((const void *)BOSS_PORTRAIT_BOTTOM, (void *)(0x06010040u + tile * 32u), 64u);
        object[0] = 140u;
        object[1] = 46u | 0x4000u;
        object[2] = (u16)(tile | 0xF000u);
        object += 4u;
        tile += 4u;
        ++count;
        x = 66u;
    }

    width = boss_fill_width(current, maximum);
    for (segment = 0u; segment < 4u; ++segment) {
        u32 filled = width < segment_capacity[segment] ? width : segment_capacity[segment];
        NativeQueueCopy(boss_healthbar_tiles[segment_style[segment]][filled],
                        (void *)(0x06010000u + tile * 32u), 128u);
        object[0] = 144u | 0x4000u;
        object[1] = (u16)((x + 32u * segment) | 0x4000u);
        object[2] = (u16)(tile | 0x8000u);
        object += 4u;
        tile += 4u;
        width -= filled;
    }
    objects_used = count + 4u;
#ifdef SS2_AU2P_BOSS_CAPTION
    /* The 64 px caption starts at the meter's left edge.
     * Keep the bar and portrait when the current frame cannot fit the name.
     */
    if (objects_used <= 126u && tile <= 1008u &&
        WORD(COPY_COUNT) <= 398u && HALF(0x05000302u) == 0x7FFFu) {
        u32 label_x = x;
        NativeQueueCopy(boss_caption_tiles, (void *)(0x06010000u + tile * 32u), 256u);
        NativeQueueCopy(boss_caption_tiles + 256u, (void *)(0x06010100u + tile * 32u), 256u);
        object[0] = 131u | 0x4000u;
        object[1] = (u16)(label_x | 0x8000u);
        object[2] = (u16)(tile | 0x8000u);
        object[4] = 131u | 0x4000u;
        object[5] = (u16)((label_x + 32u) | 0x8000u);
        object[6] = (u16)((tile + 8u) | 0x8000u);
        objects_used += 2u;
        tile += 16u;
    }
#endif
    WORD(OAM_COUNT) = objects_used;
    WORD(TILE_CURSOR) = tile;
}
#endif

void HealthbarDraw(void)
{
#ifdef SOUL_ACCESSORY_ENABLED
    SoulAccessoryClearSoulHud();
    SoulAccessoryMatchSlotArt();
#endif
    u32 pool = WORD(ENEMY_POOL);
    u32 mask = WORD(ENEMY_MASK);
    u32 slot;

    if ((WORD(SCENE_FLAGS) & 0x2Cu) || !mask || (pool & 3u) || pool < 0x02000000u ||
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
#ifdef BOSS_HEALTHBAR_ENABLED
        if (is_first_boss(slot)) {
            draw_boss_bar(current, maximum);
            continue;
        }
#endif
        world_x = (s32)WORD(actor + 0x14u) >> 8;
        world_y = (s32)WORD(actor + 0x18u) >> 8;
        NativeWorldToScene((s16)world_x, (s16)world_y, &screen_x, &screen_y);
        draw_bar((s32)screen_x - 16, (s32)screen_y - 24,
                 fill_width(current, maximum));
    }
}
