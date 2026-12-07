#include "info_title.h"
#include "info_pages.h"

#define OPEN 1u
#define PAGE_RESIDENT 2u
#define PAGE_SHIFT 8u
#define PAGE_MASK (255u << PAGE_SHIFT)
_Static_assert(INFO_PAGE_COUNT > 0 && INFO_PAGE_COUNT <= 256, "Info page count");
_Static_assert(INFO_PAGE_BYTES == 20480, "Info tiled page geometry");
extern void NativeQueueCopy(const void *source, void *destination, u32 bytes);

#ifdef TITLE_INFO_HOST_TEST
extern u32 TitleInfoHostContext[2], TitleInfoHostValid;
extern u32 TitleInfoHostCount, TitleInfoHostTile, TitleInfoHostCopies, TitleInfoHostBase;
extern u16 TitleInfoHostPressed, TitleInfoHostRepeat, TitleInfoHostDisplay;
extern u16 TitleInfoHostColor1, TitleInfoHostColor15;
extern volatile u16 TitleInfoHostOam[512];
#define COUNT TitleInfoHostCount
#define TILE TitleInfoHostTile
#define COPIES TitleInfoHostCopies
#define BASE TitleInfoHostBase
#define PRESSED TitleInfoHostPressed
#define REPEAT TitleInfoHostRepeat
#define DISPLAY TitleInfoHostDisplay
#define COLOR1 TitleInfoHostColor1
#define COLOR15 TitleInfoHostColor15
#define OAM TitleInfoHostOam
#else
#define WORD(a) (*(volatile u32 *)(a))
#define HALF(a) (*(volatile u16 *)(a))
#ifdef SS2_AU2P_TITLE_INFO
#define COUNT WORD(0x030028B4u)
#define TILE WORD(0x030028B8u)
#define COPIES WORD(0x03002358u)
#define BASE WORD(0x030028BCu)
#define PRESSED HALF(0x03001324u)
#define REPEAT HALF(0x03001308u)
#define TITLE_CONTROL 0x03002810u
#define OAM ((volatile u16 *)0x03001330u)
#else
#define COUNT WORD(0x03002954u)
#define TILE WORD(0x03002958u)
#define COPIES WORD(0x030023F8u)
#define BASE WORD(0x0300295Cu)
#define PRESSED HALF(0x030013C4u)
#define REPEAT HALF(0x030013A8u)
#define TITLE_CONTROL 0x030028B0u
#define OAM ((volatile u16 *)0x030013D0u)
#endif
#define DISPLAY HALF(0x04000000u)
#define COLOR1 HALF(0x050003C2u)
#define COLOR15 HALF(0x050003DEu)
#endif

static volatile u32 *context(void)
{
#ifdef TITLE_INFO_HOST_TEST
    volatile u32 *tail = TitleInfoHostContext;
    if (!TitleInfoHostValid) return (volatile u32 *)0;
#else
    u32 base = WORD(TITLE_CONTROL + 0x20u), header, next;
    volatile u32 *tail;
    if (WORD(TITLE_CONTROL + 8u) != 1u || (base & 3u) ||
        base < 0x02000010u || base > 0x02040000u - 520u)
        return (volatile u32 *)0;
    header = base - 16u;
    next = WORD(header + 4u);
    if (!(WORD(header) & 0x80000000u) || (next & 3u) ||
        next < base + 520u || next > 0x0203FFF0u ||
        (WORD(next) & 0x7FFFFFFFu) != header)
        return (volatile u32 *)0;
    tail = (volatile u32 *)(base + 512u);
#endif
    if (tail[0] != TITLE_INFO_SIGNATURE) return (volatile u32 *)0;
    return tail;
}

static u32 budget(void)
{
    return COUNT <= 88u && TILE <= 384u && COPIES < 400u &&
        BASE == 0x06010000u && (DISPLAY & 0x1040u) == 0x1040u &&
        COLOR1 == 0x24E0u && COLOR15 == 0xFFFFu;
}

static void consume(void)
{
    PRESSED &= (u16)~0x03FFu;
    REPEAT &= (u16)~0x00F0u;
}

u32 TitleInfoInput(u32 started)
{
    volatile u32 *tail = context();
    u32 state, page, pressed, repeat;
    if (!tail) return 0u;
    state = tail[1];
    if (!(state & OPEN)) {
        if (started || !(PRESSED & 4u) || !budget()) return 0u;
        tail[1] = OPEN;
        consume();
        return 1u;
    }
    /* Corrupt/stale state and unavailable rendering fail closed, never trap
     * the user behind an invisible modal. This frame's keys remain consumed. */
    page = (state & PAGE_MASK) >> PAGE_SHIFT;
    pressed = PRESSED; repeat = REPEAT;
    if (started || page >= INFO_PAGE_COUNT || !budget() || (pressed & 2u)) {
        tail[1] = 0u;
        consume();
        return 1u;
    }
    if ((pressed & 0x200u) || (repeat & 0x40u))
        page = page ? page - 1u : INFO_PAGE_COUNT - 1u;
    else if ((pressed & 0x101u) || (repeat & 0x80u))
        page = page + 1u < INFO_PAGE_COUNT ? page + 1u : 0u;
#ifdef SS2_AU2P_TITLE_INFO
    tail[1] = OPEN | (page << PAGE_SHIFT) |
              (page == ((state & PAGE_MASK) >> PAGE_SHIFT) ? state & PAGE_RESIDENT : 0u);
#else
    tail[1] = OPEN | (page << PAGE_SHIFT);
#endif
    consume();
    return 1u;
}

#ifdef SS2_AU2P_TITLE_INFO
/* The title emits native objects before the modal. Keep its atlas at the
 * end of OBJ memory and re-upload after any queued writer to that interval. */
enum { INFO_TILE = 1024 - INFO_PAGE_BYTES / 32, INFO_ADDRESS = 0x06010000 + INFO_TILE * 32 };

static u32 page_overwritten(void)
{
    const volatile u32 *queue = *(const volatile u32 *volatile *)0x0300235c;
    u32 count = COPIES;
    for (u32 i = 0; i < count; ++i, queue += 3) {
        u32 dest = queue[1];
        u32 bytes = queue[2] & 0x7ffffffc;
        if (bytes && dest < 0x06018000 && (dest >= INFO_ADDRESS || INFO_ADDRESS - dest < bytes))
            return 1;
    }
    return 0;
}
#endif

void TitleInfoDraw(void)
{
    volatile u32 *tail = context();
    u32 page, count, tile, i;
    volatile u16 *object;
    if (!tail || !(tail[1] & OPEN)) return;
    page = (tail[1] & PAGE_MASK) >> PAGE_SHIFT;
    if (page >= INFO_PAGE_COUNT || !budget()) { tail[1] = 0u; return; }
    count = COUNT; tile = TILE;
#ifdef SS2_AU2P_TITLE_INFO
    tile = INFO_TILE;
    if (!(tail[1] & PAGE_RESIDENT) || page_overwritten()) {
        NativeQueueCopy(info_pages[page], (void *)INFO_ADDRESS, INFO_PAGE_BYTES);
        tail[1] |= PAGE_RESIDENT;
    }
#else
    NativeQueueCopy(info_pages[page], (void *)(unsigned long)(BASE + tile * 32u), INFO_PAGE_BYTES);
#endif
    /* Earlier same-priority Press Start objects would cover the modal.
     * Native emission rebuilds these each frame; preserve affine words. */
    for (i = 0; i < count; ++i)
        OAM[i * 4u] = (u16)((OAM[i * 4u] & ~0x0300u) | 0x0200u);
    object = OAM + count * 4u;
    for (i = 0; i < 40u; ++i) {
        /* Eight 32x32 objects per row; the last object's right half is offscreen. */
        object[0] = (u16)((i >> 3) * 32u);
        object[1] = (u16)(((i & 7u) * 32u) | 0x8000u);
        object[2] = (u16)((tile + i * 16u) | 0xE000u);
        object += 4;
    }
    COUNT = count + 40u;
    TILE = tile + 640u;
}
