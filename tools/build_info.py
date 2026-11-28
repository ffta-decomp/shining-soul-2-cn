#!/usr/bin/env python3
"""Render authored Info pages into build-only ROM data; no game/font inputs."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

WIDTH, HEIGHT, PAGE_BYTES = 256, 160, 20480
# Independently authored 5x7 monochrome lettering. No extracted game glyphs.
FONT = {
'A':(14,17,17,31,17,17,17),'B':(30,17,17,30,17,17,30),
'C':(14,17,16,16,16,17,14),'D':(30,17,17,17,17,17,30),
'E':(31,16,16,30,16,16,31),'F':(31,16,16,30,16,16,16),
'G':(14,17,16,23,17,17,15),'H':(17,17,17,31,17,17,17),
'I':(14,4,4,4,4,4,14),'J':(7,2,2,2,2,18,12),
'K':(17,18,20,24,20,18,17),'L':(16,16,16,16,16,16,31),
'M':(17,27,21,21,17,17,17),'N':(17,25,21,19,17,17,17),
'O':(14,17,17,17,17,17,14),'P':(30,17,17,30,16,16,16),
'Q':(14,17,17,17,21,18,13),'R':(30,17,17,30,20,18,17),
'S':(15,16,16,14,1,1,30),'T':(31,4,4,4,4,4,4),
'U':(17,17,17,17,17,17,14),'V':(17,17,17,17,17,10,4),
'W':(17,17,17,21,21,21,10),'X':(17,17,10,4,10,17,17),
'Y':(17,17,10,4,4,4,4),'Z':(31,1,2,4,8,16,31),
'0':(14,17,19,21,25,17,14),'1':(4,12,4,4,4,4,14),
'2':(14,17,1,2,4,8,31),'3':(30,1,1,14,1,1,30),
'4':(2,6,10,18,31,2,2),'5':(31,16,16,30,1,1,30),
'6':(14,16,16,30,17,17,14),'7':(31,1,2,4,8,8,8),
'8':(14,17,17,14,17,17,14),'9':(14,17,17,15,1,1,14),
' ':(0,0,0,0,0,0,0),':':(0,4,4,0,4,4,0),
'-':(0,0,0,31,0,0,0),'.':(0,0,0,0,0,12,12),
'/':(1,2,2,4,8,8,16),'+':(0,4,4,31,4,4,0),
}
LABELS = ('ABOUT','AUTHORS','FEATURES','BUILD')


def text(pixels: bytearray, value: str, x: int, y: int, limit: int) -> None:
    if not isinstance(value, str) or len(value)*6 > limit:
        raise ValueError('Info text exceeds its panel width')
    for char in value.upper():
        if char not in FONT:
            raise ValueError(f'Unsupported Info glyph: {char!r}')
        for dy, row in enumerate(FONT[char]):
            for dx in range(5):
                if row & (16 >> dx): pixels[(y+dy)*WIDTH+x+dx] = 15
        x += 6


def frame(selected: int, lines: list[str]) -> bytes:
    if len(lines) > 4: raise ValueError('Info pages support at most four lines')
    pixels = bytearray([1])*(WIDTH*HEIGHT)
    for left, right in ((8,79),(84,231)):
        for y in range(8,134):
            for x in range(left,right+1):
                dx=max(left+3-x, x-(right-3), 0)
                dy=max(11-y,y-130,0)
                if dx+dy <= 4 and (x<=left+1 or x>=right-1 or y<=9 or y>=132 or dx+dy>=3):
                    pixels[y*WIDTH+x]=15
    for i,label in enumerate(LABELS): text(pixels,label,26,27+i*24,48)
    for y in range(7):
        for x in range(min(y,6-y)+1): pixels[(27+24*selected+y)*WIDTH+16+x]=15
    for i,line in enumerate(lines): text(pixels,line,94,26+i*23,132)
    text(pixels,'UP/DN PAGE   B BACK',8,145,224)
    # Every 32x32 object owns 16 contiguous tiles in 1D mapping.
    out=bytearray()
    for oy in range(0,HEIGHT,32):
        for ox in range(0,WIDTH,32):
            for ty in range(4):
                for tx in range(4):
                    for py in range(8):
                        start=(oy+ty*8+py)*WIDTH+ox+tx*8
                        for px in range(0,8,2): out.append(pixels[start+px] | pixels[start+px+1]<<4)
    assert len(out)==PAGE_BYTES
    return bytes(out)


def generate(root: Path, output: Path, profile: dict, source_paths: list[Path]) -> dict:
    name=profile.get('info')
    if not isinstance(name,str): raise ValueError('info must name an authored config file')
    path=(root/name).resolve()
    if root/'config' not in path.parents or not path.is_file():
        raise ValueError('Info metadata must be an explicit file under config/')
    paths=sorted(set([*source_paths,path,Path(__file__).resolve()]))
    # Content fingerprint works from a source archive and includes uncommitted
    # source bytes; no timestamp, Git state, absolute path or network dependency.
    digest=hashlib.sha256()
    pins=[]
    for p in paths:
        data=p.read_bytes(); label=str(p.relative_to(root))
        digest.update(label.encode()+b'\0'+len(data).to_bytes(8,'little')+data)
        pins.append({'path':label,'sha256':hashlib.sha256(data).hexdigest()})
    digest.update(json.dumps(profile,sort_keys=True,separators=(',',':')).encode())
    source_id=digest.hexdigest()
    cfg=json.loads(path.read_text())
    lines=[cfg['about'],['PATCH: '+cfg['author'],'BASE: '+cfg['base'],'REPAIR: '+cfg['repair'],cfg['organization']],
           profile['info_features'],[profile['info_version'],'CODE: '+source_id[:8], 'INPUT: '+profile['rom']['sha256'][:8],'SELECT: INFO']]
    pages=[frame(i,page) for i,page in enumerate(lines)]
    target=output/'info_pages.h'
    header=['/* Build-only authored Info graphics. Not extracted game assets. */',
            '#define INFO_PAGE_COUNT 4u','#define INFO_PAGE_BYTES 20480u',
            'static const u32 info_pages[4][5120] = {']
    import struct
    for page in pages:
        header.append('{')
        words=struct.unpack('<5120I',page)
        for i in range(0,len(words),8): header.append(','.join(f'0x{x:08x}u' for x in words[i:i+8])+',')
        header.append('},')
    header.append('};')
    target.write_text('\n'.join(header)+'\n')
    # Native-size indexed preview for explicit tooling, not runtime evidence.
    (output/'info-pages.json').write_text(json.dumps({'source_id':source_id,'pages':lines,'pins':pins},indent=2)+'\n')
    return {'source_id':source_id,'inputs':pins,'header_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),
            'page_count':len(pages),'rom_bytes':len(pages)*PAGE_BYTES,'runtime_framebuffer_bytes':0}
