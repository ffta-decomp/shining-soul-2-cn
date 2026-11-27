#include "warehouse_browser_ui.h"
#include "warehouse_browser.h"

#define KEY_A 1u
#define KEY_B 2u
#define KEY_R 0x100u
#define KEY_L 0x200u
#define EMPTY_HAND 22u
#define UI_VISIBLE 0x100u
#define UI_CANCELED 0x200u

static volatile u32 *field(void *manager, u32 offset)
{
    return (volatile u32 *)((u8 *)manager + offset);
}

static volatile u16 *input(u32 index)
{
#ifdef WAREHOUSE_BROWSER_UI_HOST_TEST
    return &WarehouseBrowserUiHostInput[index];
#else
    if (!index)
        return (volatile u16 *)0x030013C4u;
    if (index == 1u)
        return (volatile u16 *)0x030013A8u;
    return (volatile u16 *)0x030013ACu;
#endif
}

static u32 valid_manager(void *manager)
{
#ifdef WAREHOUSE_BROWSER_UI_HOST_TEST
    if (!manager || manager != WarehouseBrowserUiHostManager)
        return 0;
#else
    u32 address = (u32)manager;
    if ((address & 3u) || address < 0x02000000u ||
        address > 0x02040000u - 0x644u ||
        manager != *(void *volatile *)0x03006500u)
        return 0;
#endif
    return *field(manager, 0u) == 4u && WarehouseBrowserReady(manager);
}

static void consume(u16 pressed)
{
    *input(0u) &= (u16)~pressed;
}

static void refresh(void *manager)
{
    u32 state = *field(manager, 0x18u);
    u32 cursor = *field(manager, 4u);
    *field(manager, 8u) = 100u;
    *(volatile u16 *)((u8 *)manager + 0x6Au) = 100u;
    *field(manager, 0x2Cu) = 1u;
    if (WarehouseBrowserUiState())
        *WarehouseBrowserUiState() = 60u | (*WarehouseBrowserUiState() & (UI_VISIBLE | UI_CANCELED));
    if (state == 13u && cursor < 15u)
        *field(manager, 0xF0u) = (u32)(unsigned long)((u8 *)manager + 0x104u +
                               (*field(manager, 0x44u) * 15u + cursor) * 16u);
}

static void turn_page(void *manager, u32 reverse)
{
    u32 owner = WarehouseBrowserOwner();
    u32 pages;
    u32 page = *field(manager, 0x44u);
    u32 step;
    if (owner >= 8u)
        return;
    pages = WarehouseBrowserPages(owner);
    if (pages < 1u || pages > 5u || page >= pages)
        return;
    if ((!reverse && page + 1u < pages) || (reverse && page)) {
        *field(manager, 0x44u) = reverse ? page - 1u : page + 1u;
        refresh(manager);
        return;
    }
    /* Native bank pickups retain source ownership until placement, including
     * direct currency-count updates. Do not replace their backing cache.
     * A bag-held item still belongs to the active character and may cross.
     */
    if (*field(manager, 0x1Cu) != 13u) {
        for (step = 1u; step <= 8u; ++step) {
            u32 next = reverse ? (owner + 8u - step) & 7u : (owner + step) & 7u;
            if (!WarehouseBrowserSelect(manager, next))
                continue;
            pages = WarehouseBrowserPages(next);
            if (pages < 1u || pages > 5u)
                return; /* Storage authenticates pages before exposing owner. */
            *field(manager, 0x48u) = pages;
            *field(manager, 0x44u) = reverse ? pages - 1u : 0u;
            refresh(manager);
            return;
        }
        return;
    }
    *field(manager, 0x44u) = reverse ? pages - 1u : 0u;
    refresh(manager);
}

void WarehouseBrowserUiBeforeInput(void *manager)
{
    u32 state;
    u32 foreign;
    u16 pressed;
    if (!valid_manager(manager))
        return;
    state = *field(manager, 0x18u);
    foreign = WarehouseBrowserOwner() != WarehouseBrowserCurrentSlot();
    pressed = *input(0u);
    if (WarehouseBrowserUiState()) {
        *WarehouseBrowserUiState() &= ~UI_CANCELED;
        if (((*input(1u) | *input(2u)) & 0xF0u) || (pressed & (KEY_A | KEY_B))) {
            if (*WarehouseBrowserUiState() & UI_VISIBLE) {
                *(volatile u16 *)((u8 *)manager + 0x6Au) = 100u;
                *field(manager, 0x2Cu) = 1u;
            }
            *WarehouseBrowserUiState() = UI_CANCELED;
        }
    }

    /* The original purchase path writes active-character +72. Foreign banks
     * expose existing unlocked pages only; neither money nor progress changes.
     */
    if (foreign && state == 15u) {
        *field(manager, 0x18u) = 14u;
        *field(manager, 4u) = *field(manager, 0x48u) - 1u;
        consume(KEY_A | KEY_B | KEY_L | KEY_R);
        refresh(manager);
        return;
    }
    if (foreign && state == 14u && (pressed & KEY_A) &&
        *field(manager, 4u) >= *field(manager, 0x48u))
        consume(KEY_A);

    if (foreign && (pressed & KEY_A) &&
        (state == 13u || *field(manager, 0x1Cu) == 13u) &&
        !WarehouseBrowserPrepareMutation(manager))
        consume(KEY_A);

    if (!(pressed & (KEY_L | KEY_R)))
        return;
    /* A page/owner change and an ownership transaction must never share the
     * same native input pass: target cache reservation was checked above for
     * the old owner. Require a fresh A after navigation.
     */
    consume(KEY_L | KEY_R | KEY_A | KEY_B);
    *input(1u) &= (u16)~0xF0u;
    *input(2u) &= (u16)~0xF0u;
    if (state == 20u || (*field(manager, 0x28u) & 1u))
        return;
    if (WarehouseBrowserUiState())
        *WarehouseBrowserUiState() &= ~UI_CANCELED;
    turn_page(manager, (pressed & KEY_L) != 0u);
}

void WarehouseBrowserUiAfterInput(void *manager)
{
    u32 owner;
    u32 pages;
    if (!valid_manager(manager))
        return;
    owner = WarehouseBrowserOwner();
    if (owner >= 8u)
        return;
    pages = WarehouseBrowserPages(owner);
    if (pages < 1u || pages > 5u)
        return;
    *field(manager, 0x48u) = pages;
    if (*field(manager, 0x44u) >= pages) {
        *field(manager, 0x44u) = 0u;
        refresh(manager);
    }
}

static volatile u16 *hud_map(void)
{
#ifdef WAREHOUSE_BROWSER_UI_HOST_TEST
    return WarehouseBrowserUiHostHudMap;
#else
    return (volatile u16 *)0x03005800u;
#endif
}

void WarehouseBrowserUiDrawPost(void *manager)
{
    const u16 *name;
    u16 *caption;
    u32 *ui;
    u32 count = 0u;
    u32 index;
    u32 state;
    u32 empty = 0u;
    u32 pages;
    if (!valid_manager(manager))
        return;
    ui = WarehouseBrowserUiState();
    caption = WarehouseBrowserCaption();
    name = WarehouseBrowserName();
    state = *field(manager, 0x18u);
    if (!ui || !caption || !name)
        return;
    if (state != 13u && state != 14u)
        return;
    if ((*field(manager, 0x28u) & 3u) || (*ui & UI_CANCELED))
        return;
    pages = *field(manager, 0x48u);
    if (pages < 1u || pages > 5u || *field(manager, 0x44u) >= pages)
        return;
    if (state == 13u && *field(manager, 4u) < 15u) {
        u32 slot = *field(manager, 4u) + *field(manager, 0x44u) * 15u;
        empty = !*(volatile u16 *)((u8 *)manager + 0x104u + slot * 16u);
    }
    if (!(*ui & 255u) && !empty) {
        if (*ui & UI_VISIBLE) {
            /* Next native pass restores the selected item's description. */
            *(volatile u16 *)((u8 *)manager + 0x6Au) = 100u;
            *field(manager, 0x2Cu) = 1u;
            *ui &= ~UI_VISIBLE;
        }
        return;
    }
    if (WarehouseBrowserOwner() >= 8u)
        return;
    caption[count++] = (u16)(0xF0u + WarehouseBrowserOwner());
    caption[count++] = 0xFFu; /* Actual pinned SC blank glyph. */
    for (index = 0u; index < 8u; ++index) {
        u16 glyph = name[index];
        if (glyph == 0xFFFDu || (glyph & 0x8000u) || !glyph || glyph > 0x700u)
            break;
        caption[count++] = glyph;
    }
    caption[count++] = 0xFFu;
    caption[count++] = (u16)(0xF0u + *field(manager, 0x44u));
    caption[count++] = 0xA2u; /* Actual pinned SC slash glyph. */
    caption[count++] = (u16)(0xEFu + pages);
    caption[count] = 0xFFFDu;
    /* At most 14 glyphs fit x=1..28. Clear only the native description rows,
     * then reuse its existing native glyph and deferred upload machinery.
     */
    for (index = 18u * 32u; index < 20u * 32u; ++index)
        hud_map()[index] = 0u;
    WarehouseBrowserUiNativeRows(18u, 2u);
    WarehouseBrowserUiNativePrint(caption, 1u, 18u);
    *ui |= UI_VISIBLE;
    if (*ui & 255u)
        --*ui;
}
