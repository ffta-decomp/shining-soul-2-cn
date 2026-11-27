"""Deterministic BPS1 emission and bounded, checksum-validating application.

The writer uses SourceRead and TargetRead. The independent reader accepts all
four BPS actions, including overlapping TargetCopy, as described by byuu's
public-domain BPS specification. No ROM data is discovered implicitly.
"""
from __future__ import annotations

import struct
import zlib

MAX_SIZE = 0x02000000


def _number(value: int) -> bytes:
    if value < 0:
        raise ValueError("Negative BPS integer")
    result = bytearray()
    while True:
        octet = value & 0x7f
        value >>= 7
        if value == 0:
            result.append(octet | 0x80)
            return bytes(result)
        result.append(octet)
        value -= 1


def create(source: bytes, target: bytes, metadata: bytes = b"") -> bytes:
    if max(len(source), len(target)) > MAX_SIZE:
        raise ValueError("BPS input exceeds the GBA 32 MiB limit")
    if len(metadata) > 0x100000:
        raise ValueError("BPS metadata exceeds 1 MiB")
    patch = bytearray(b"BPS1")
    patch += _number(len(source)) + _number(len(target)) + _number(len(metadata))
    patch += metadata
    pos = 0
    while pos < len(target):
        start = pos
        equal = pos < len(source) and source[pos] == target[pos]
        if equal:
            limit = min(len(source), len(target))
            while pos < limit and source[pos] == target[pos]:
                pos += 1
            patch += _number(((pos - start - 1) << 2) | 0)
        else:
            while pos < len(target) and (pos >= len(source) or source[pos] != target[pos]):
                pos += 1
            patch += _number(((pos - start - 1) << 2) | 1)
            patch += target[start:pos]
    patch += struct.pack("<II", zlib.crc32(source), zlib.crc32(target))
    patch += struct.pack("<I", zlib.crc32(patch))
    return bytes(patch)


def apply(source: bytes, patch: bytes) -> bytes:
    if len(patch) < 19 or patch[:4] != b"BPS1":
        raise ValueError("Invalid BPS1 header or truncated patch")
    source_crc, target_crc, patch_crc = struct.unpack_from("<III", patch, len(patch) - 12)
    if zlib.crc32(patch[:-4]) != patch_crc:
        raise ValueError("BPS patch CRC32 mismatch")
    if zlib.crc32(source) != source_crc:
        raise ValueError("BPS source CRC32 mismatch")
    end = len(patch) - 12
    cursor = 4

    def number() -> int:
        nonlocal cursor
        value, scale = 0, 1
        for _ in range(10):
            if cursor >= end:
                raise ValueError("Truncated BPS integer")
            octet = patch[cursor]
            cursor += 1
            value += (octet & 0x7f) * scale
            if octet & 0x80:
                return value
            scale <<= 7
            value += scale
        raise ValueError("BPS integer exceeds supported bounds")

    source_size, target_size, metadata_size = number(), number(), number()
    if source_size != len(source):
        raise ValueError("BPS source size mismatch")
    if max(source_size, target_size) > MAX_SIZE:
        raise ValueError("BPS target exceeds the GBA 32 MiB limit")
    if metadata_size > 0x100000 or cursor + metadata_size > end:
        raise ValueError("BPS metadata exceeds patch bounds")
    cursor += metadata_size
    result = bytearray()
    source_relative = target_relative = 0
    while len(result) < target_size:
        action = number()
        kind, length = action & 3, (action >> 2) + 1
        if length > target_size - len(result):
            raise ValueError("BPS action exceeds target bounds")
        if kind == 0:
            start = len(result)
            if start + length > len(source):
                raise ValueError("BPS SourceRead exceeds source bounds")
            result.extend(source[start:start + length])
        elif kind == 1:
            if cursor + length > end:
                raise ValueError("BPS TargetRead exceeds patch bounds")
            result.extend(patch[cursor:cursor + length])
            cursor += length
        else:
            offset = number()
            delta = -(offset >> 1) if offset & 1 else offset >> 1
            if kind == 2:
                source_relative += delta
                if source_relative < 0 or source_relative + length > len(source):
                    raise ValueError("BPS SourceCopy exceeds source bounds")
                result.extend(source[source_relative:source_relative + length])
                source_relative += length
            else:
                target_relative += delta
                if target_relative < 0 or target_relative >= len(result):
                    raise ValueError("BPS TargetCopy precedes available target data")
                for _ in range(length):
                    result.append(result[target_relative])
                    target_relative += 1
    if cursor != end:
        raise ValueError("Trailing BPS action data")
    if zlib.crc32(result) != target_crc:
        raise ValueError("BPS target CRC32 mismatch")
    return bytes(result)
