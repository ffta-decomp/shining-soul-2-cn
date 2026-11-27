#include "warehouse_avatar.h"

static u16 read16(const u8 *p)
{
    return (u16)(p[0] | (u16)p[1] << 8);
}

static u32 read32(const u8 *p)
{
    return (u32)p[0] | (u32)p[1] << 8 | (u32)p[2] << 16 | (u32)p[3] << 24;
}

static u32 in_rom(const u8 *p, u32 bytes)
{
    unsigned long address = (unsigned long)p;
#ifdef WAREHOUSE_AVATAR_HOST_TEST
    unsigned long base = (unsigned long)WarehouseAvatarHostRom;
    u32 length = WarehouseAvatarHostRomBytes;
#else
    unsigned long base = 0x08000000u;
    u32 length = 0x02000000u;
#endif
    return address >= base && address - base <= length &&
           bytes <= length - (u32)(address - base);
}

static u32 span_size(const u8 *begin, const u8 *end, u32 *size)
{
    unsigned long first = (unsigned long)begin;
    unsigned long last = (unsigned long)end;
    if (!in_rom(begin, 1u) || !in_rom(end, 0u) || last <= first ||
        last - first > 0x02000000u)
        return 0;
    *size = (u32)(last - first);
    return 1;
}

static const u8 *relative(const u8 *base, const u8 *end, u32 offset,
                          u32 bytes)
{
    u32 size;
    if (!span_size(base, end, &size) || offset > size || bytes > size - offset)
        return (const u8 *)0;
    return base + offset;
}

u32 WarehouseAvatarPrepare(u32 raw_class, u32 variant, u8 tiles128[128],
                           u16 palette16[16])
{
    const u8 *metadata, *metadata_end, *pixels, *palette, *palette_end;
    const u8 *animation, *list, *frame, *object, *source;
    u32 resource, id, pixel_bytes, palette_bytes;
    u32 frame_index, tile, x, y;
    u16 attr0, attr1, attr2;
    unsigned long output = (unsigned long)tiles128;
    unsigned long colors = (unsigned long)palette16;
    if (raw_class > 8u || variant >= 16u || !tiles128 || !palette16 ||
        (output <= colors ? colors - output < 128u : output - colors < 32u))
        return 0;
#ifdef WAREHOUSE_AVATAR_HOST_TEST
    resource = WarehouseAvatarHostClassResource(raw_class);
#else
    resource = read32((const u8 *)(0x0843EF5Cu + raw_class * 0x58u));
#endif
    if ((resource >> 16) != 5u || (resource & 0xFFFFu) > 0x86u)
        return 0;
    id = resource & 0xFFFFu;
    metadata = WarehouseAvatarNativeResolve(resource);
    metadata_end = WarehouseAvatarNativeResolve(resource + 1u);
    pixels = WarehouseAvatarNativeResolve(0x60000u | id);
    palette = WarehouseAvatarNativeResolve(0x80000u | id);
    palette_end = WarehouseAvatarNativeResolve(0x60000u | (id + 1u));
    if (!relative(metadata, metadata_end, 0u, 12u) ||
        !span_size(pixels, palette, &pixel_bytes) || pixel_bytes < 512u ||
        !span_size(palette, palette_end, &palette_bytes) || palette_bytes != 512u)
        return 0;
    if (read16(metadata) == 0u || read16(metadata + 2u) <= 8u)
        return 0;
    animation = relative(metadata, metadata_end, read32(metadata + 8u), 9u * 12u);
    if (!animation)
        return 0;
    animation += 8u * 12u;
    if (!read16(animation + 4u))
        return 0;
    list = relative(animation, metadata_end, read32(animation + 8u), 4u);
    if (!list)
        return 0;
    frame_index = read16(list);
    if (frame_index >= read16(metadata))
        return 0;
    frame = relative(metadata, metadata_end, read32(metadata + 4u),
                     (frame_index + 1u) * 12u);
    if (!frame)
        return 0;
    frame += frame_index * 12u;
    if (read16(frame + 2u) != 1u)
        return 0;
    object = relative(frame, metadata_end, read32(frame + 8u), 8u);
    if (!object)
        return 0;
    attr0 = read16(object);
    attr1 = read16(object + 2u);
    attr2 = read16(object + 4u);
    /* All nine native idle portraits have one non-affine, unflipped, 4bpp
     * square 32x32 object, palette index zero. Reject other frame layouts.
     */
    if ((attr0 & 0xFF00u) || (attr1 & 0xFE00u) != 0x8000u ||
        (attr2 & 0xF000u))
        return 0;
    tile = attr2 & 0x0FFFu;
    if (tile * 32u > pixel_bytes - 512u)
        return 0;
    source = pixels + tile * 32u;
    /* Everything is authenticated before either output is changed. Sample
     * only the 24x20 head/shoulder rectangle at (4,0), not the whole body.
     */
    for (x = 0u; x < 128u; ++x)
        tiles128[x] = 0u;
    for (y = 0u; y < 16u; ++y) {
        u32 sy = (y * 20u) >> 4;
        for (x = 0u; x < 16u; ++x) {
            u32 sx = 4u + ((x * 24u) >> 4);
            u32 input_byte = ((sy >> 3) * 4u + (sx >> 3)) * 32u +
                             (sy & 7u) * 4u + ((sx & 7u) >> 1);
            u32 nibble = (source[input_byte] >> ((sx & 1u) * 4u)) & 15u;
            u32 output_byte = ((y >> 3) * 2u + (x >> 3)) * 32u +
                              (y & 7u) * 4u + ((x & 7u) >> 1);
            tiles128[output_byte] |= (u8)(nibble << ((x & 1u) * 4u));
        }
    }
    palette += variant * 32u;
    for (x = 0u; x < 16u; ++x)
        palette16[x] = read16(palette + x * 2u);
    return 1;
}

u32 WarehouseAvatarPaletteKey(u32 raw_class, u32 variant)
{
    const u8 *palette, *end;
    u32 resource, bytes;
    if (raw_class > 8u || variant >= 16u)
        return 0;
#ifdef WAREHOUSE_AVATAR_HOST_TEST
    resource = WarehouseAvatarHostClassResource(raw_class);
#else
    resource = read32((const u8 *)(0x0843EF5Cu + raw_class * 0x58u));
#endif
    if ((resource >> 16) != 5u || (resource & 0xFFFFu) > 0x86u)
        return 0;
    resource &= 0xFFFFu;
    palette = WarehouseAvatarNativeResolve(0x80000u | resource);
    end = WarehouseAvatarNativeResolve(0x60000u | (resource + 1u));
    if (((unsigned long)palette & 3u) || !span_size(palette, end, &bytes) ||
        bytes != 512u)
        return 0;
    return (u32)(unsigned long)palette;
}
