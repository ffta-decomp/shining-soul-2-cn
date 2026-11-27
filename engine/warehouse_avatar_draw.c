#include "warehouse_avatar.h"
#include "warehouse_browser.h"

#ifdef WAREHOUSE_AVATAR_DRAW_HOST_TEST
extern u32 WarehouseAvatarHostOamCount, WarehouseAvatarHostTileCursor;
extern u32 WarehouseAvatarHostVramBase, WarehouseAvatarHostCopyCount;
extern u16 WarehouseAvatarHostDisplay;
extern volatile u16 WarehouseAvatarHostOam[512];
extern void *WarehouseAvatarHostManager;
extern u32 WarehouseAvatarHostPending;
#define OAM_COUNT WarehouseAvatarHostOamCount
#define TILE_CURSOR WarehouseAvatarHostTileCursor
#define VRAM_BASE WarehouseAvatarHostVramBase
#define COPY_COUNT WarehouseAvatarHostCopyCount
#define DISPLAY WarehouseAvatarHostDisplay
#define OAM WarehouseAvatarHostOam
#else
#define WORD(address) (*(volatile u32 *)(address))
#define OAM_COUNT WORD(0x03002954u)
#define TILE_CURSOR WORD(0x03002958u)
#define VRAM_BASE WORD(0x0300295Cu)
#define COPY_COUNT WORD(0x030023F8u)
#define DISPLAY (*(volatile u16 *)0x04000000u)
#define OAM ((volatile u16 *)0x030013D0u)
#endif

static u32 field(const void *p, u32 offset)
{
    return *(const u32 *)((const u8 *)p + offset);
}

/* A queued source belongs to VBlank until consumed. Never repurpose its
 * character-owned cache early, including a second owner change in one tick. */
static u32 pending_source(const u8 *tiles)
{
#ifdef WAREHOUSE_AVATAR_DRAW_HOST_TEST
    (void)tiles;
    return WarehouseAvatarHostPending;
#else
    u32 count = COPY_COUNT, queue = WORD(0x030023FCu), index;
    if (count > 400u || (queue & 3u) || queue < 0x02000000u ||
        queue > 0x02040000u - count * 12u)
        return 1;
    for (index = 0; index < count; ++index) {
        const u32 *entry = (const u32 *)(queue + index * 12u);
        u32 source = entry[0], bytes = entry[2] & 0x7FFFFFFFu;
        u32 cache = (u32)tiles;
        if (source <= cache ? cache - source < bytes : source - cache < 128u)
            return 1;
    }
    return 0;
#endif
}

static void owner_digit(u8 *out, const u16 *palette, u32 owner)
{
    /* Authored five-by-seven digits; no extracted game font or tiles. */
    static const u8 rows[8][7] = {
        {4,12,4,4,4,4,14}, {14,17,1,2,4,8,31},
        {30,1,1,14,1,1,30}, {2,6,10,18,31,2,2},
        {31,16,16,30,1,1,30}, {14,16,16,30,17,17,14},
        {31,1,2,4,8,8,8}, {14,17,17,14,17,17,14}
    };
    u32 x,y,i,light=1u,dark=1u,high=0u,low=94u;
    for (i=1u;i<16u;++i) {
        u32 color=palette[i];
        u32 value=(color&31u)+((color>>5)&31u)+((color>>10)&31u);
        if (value>high) { high=value; light=i; }
        if (value<low) { low=value; dark=i; }
    }
    for (i=0;i<32u;++i) out[i]=0;
    for (y=0;y<7u;++y) for (x=0;x<5u;++x) if(rows[owner][y]&(16u>>x)) {
        u32 px=x+2u,py=y+1u,index=py*4u+(px>>1),shift=(px&1u)*4u;
        out[index]=(u8)((out[index]&~(15u<<shift))|(dark<<shift));
    }
    for (y=0;y<7u;++y) for (x=0;x<5u;++x) if(rows[owner][y]&(16u>>x)) {
        u32 px=x+1u,index=y*4u+(px>>1),shift=(px&1u)*4u;
        out[index]=(u8)((out[index]&~(15u<<shift))|(light<<shift));
    }
}

void WarehouseAvatarDraw(void)
{
    void *manager;
    u8 *tiles;
    u16 *palette;
    u32 *stamp;
    u32 owner,raw_class,variant,wanted,key,lease,count,tile,index;
    volatile u16 *object;
#ifdef WAREHOUSE_AVATAR_DRAW_HOST_TEST
    manager=WarehouseAvatarHostManager;
#else
    manager=*(void *volatile *)0x03006500u;
    if ((u32)manager < 0x02000000u || (u32)manager > 0x0203F9BCu ||
        ((u32)manager & 3u)) return;
#endif
    if (!WarehouseBrowserReady(manager) || field(manager,0u)!=4u ||
        (field(manager,0x18u)!=13u && field(manager,0x18u)!=14u) ||
        (field(manager,0x28u)&3u) || (DISPLAY&0x1040u)!=0x1040u)
        return;
    count=OAM_COUNT; tile=TILE_CURSOR;
    if (count>126u || tile>1021u || COPY_COUNT>398u || VRAM_BASE!=0x06010000u)
        return;
    owner=WarehouseBrowserOwner(); raw_class=WarehouseBrowserClass();
    variant=WarehouseBrowserAppearance();
    if (owner>=8u || raw_class>8u || variant>=16u) return;
    stamp=WarehouseBrowserUiState(); tiles=WarehouseBrowserAvatarTiles();
    palette=WarehouseBrowserAvatarPalette();
    if (!stamp || !tiles || !palette) return;
    wanted=(owner+1u)|(raw_class<<4)|(variant<<8)|0x10000u;
    if (*stamp!=wanted) {
        if (pending_source(tiles)) return;
        if (!WarehouseAvatarPrepare(raw_class,variant,tiles,palette)) return;
        key=WarehouseAvatarPaletteKey(raw_class,variant);
        if (!key) return;
        /* Pack only the left half-face, as requested. The spare third tile
         * becomes the owner digit; the fourth holds an aligned ROM key. */
        for (index=0;index<32u;++index) tiles[32u+index]=tiles[64u+index];
        owner_digit(tiles+64u,palette,owner);
        *(u32 *)(void *)(tiles+96u)=key;
        *stamp=wanted;
    }
    key=*(const u32 *)(const void *)(tiles+96u);
    lease=WarehouseBrowserAvatarAcquire(key,(u16)variant);
    if (lease<4u || lease>6u) return;
    /* Both native registries lease this bank, but generic UI code may bypass
     * them. Refuse a collision with any object already emitted this frame. */
    for (index=0;index<count;++index) {
        u16 a=OAM[index*4u],c=OAM[index*4u+2u];
        if ((a&0x300u)==0x200u) continue;
        if ((a&0x2000u) || (c>>12)==lease) return;
    }
    WarehouseBrowserNativeLoadPalette(16u+lease,palette,1u);
    WarehouseBrowserNativeQueueCopy(tiles,(void *)(unsigned long)(VRAM_BASE+tile*32u),96u);
    object=OAM+count*4u;
    object[0]=60u|0x8000u; /* Vertical 8x16, left half-face. */
    object[1]=164u;
    object[2]=(u16)(tile|(lease<<12));
    object+=4u;
    object[0]=80u; /* Square 8x8 authored owner number, below the face. */
    object[1]=164u;
    object[2]=(u16)((tile+2u)|(lease<<12));
    OAM_COUNT=count+2u; TILE_CURSOR=tile+3u;
}
