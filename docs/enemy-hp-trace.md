# Enemy HP and frame hook investigation

This first prototype targets only the fixed simplified-Chinese AU2J ROM:
SHA-256 `45ac38bb1bfba779592b5c79ce94982cf7c00fda5b3c5b84735e55c77d6fc989`.
The European source below helped identify behavior; all addresses listed as JP
were checked against this exact input. No European address is installed as a
hook without a separate JP check.

## Source used as a guide

[SS2Decomp](https://github.com/MatyMeatBoy/SS2Decomp), read-only revision
`42f75d70933a0dbf45dbb22f0b0c5eb3fffe0f3b`, specifically
`src/code_08017F7C.c`, `src/code_080153A4.c` and `src/code_08006D24.c`.
It targets Europe AU2P. The JP structures differ: the native enemy stride is
`0x454`, whereas the European source uses `0x2E0`. Public US/World cheat
addresses were not used as verified JP bindings.

## Native JP bindings

| Binding | Observed value | Evidence |
| --- | --- | --- |
| Enemy pool pointer | `*(u32 *)0x030057B4` | Pool allocator and active-enemy queries in actual ROM |
| Enemy active mask | `*(u32 *)0x030057BC`, bits 0..4 | Five-slot native query loops |
| Enemy stride | `0x454` | Literal at ROM `0x197B8` and pool initialization |
| Current health | signed halfword, actor `+0x5C` | Native damage routine `0x08019824` |
| Maximum health | signed halfword, actor `+0x1D6` | Native initialization `0x08017CE4..0x08017D00` |
| Pending damage | halfword, actor `+0x4A` | Native damage subtracts low 15 bits then clears it |
| World position | signed words, actor `+0x14`, `+0x18`, Q8 | Native projection callers and runtime position changes |
| Combat team | signed byte, actor `+0x1DC` | Native task initialization; first slime is 2 |
| State | halfword, actor `+0x0C` | Native task switch; native death routine writes 11 |
| Removed flag | halfword, actor `+0x7A`, bit 0 | Native enemy-task exit condition |
| Enemy task | `0x08017A78` | Constructor callback literal and task body |
| World-to-screen projection | `0x0800B570` | Actual native floating-number caller |
| Scene sprite suppression | `*(u32 *)0x03003518 & 0x2C` | Native predicates `0x0800C5E8`, `0x0800C61C`, `0x0800C684` |

Native initialization scales the template's HP for participant count, multiplies
it by three, and stores the same result into both current and maximum health.
Therefore the denominator can use the original actor field rather than a
sidecar that guesses maximum health from the first observed value.

## Runtime verification

The existing mGBA core was driven through a cold boot and native new-game path.
No save file or RAM edit was needed to reach the first forest slime. Four
snapshots have the same first active actor at `0x020076E0`:

| Snapshot | Current HP | Maximum HP | State | Team |
| --- | ---: | ---: | ---: | ---: |
| `intro-end` | 60 | 60 | 0 | 2 |
| `attack-b` | 50 | 60 | 0 | 2 |
| `movement-down` | 50 | 60 | 0 | 2 |
| `attack-a-up` | 40 | 60 | 0 | 2 |

These are natural combat changes, not injected HP values. Private RAM, frames,
input scripts and savestates are outside this repository under
`/Users/bhe/projects/ffta_data/shining-soul-2-analysis-20261127/runtime/`.
This confirms current/max health fields for the first slime; it is not yet a
regression result for bosses, alternate species, multiplayer or save reload.

The world-to-screen function takes only four arguments:
`(s16 x, s16 y, s16 *out_x, s16 *out_y)`. Its native return value is always one,
not a visibility predicate. Its camera/offset structure is at `0x03003210`;
scroll is at `+0x7C/+0x7E`, and scene draw offsets are at `+0x84/+0x86`.

Menu snapshots confirm why an active-mask check alone is insufficient:

| Native state | Scene flags | Enemy active mask | World visible |
| --- | --- | --- | --- |
| Field | `0x000` | `0x1` | Yes |
| Start action ring | `0x400` | `0x1` | Yes |
| Status screen | `0x404` | `0x1` | No |
| Resume | `0x000` | `0x1` | Yes |

The overlay should use the same `0x2C` sprite-suppression mask as the native
enemy renderer, then require live health, a positive native maximum, combat
team two, and no removal flag. This preserves the action-ring field view and
suppresses bars on the status screen. The prototype does not yet prove every
world-hiding transition or species-specific sprite invisibility rule.

## Hook: after the native sprite queue walk

The JP `RenderQueuedSpriteDrawRequests` routine is at `0x08008B18`.
It reads the draw-list head from `0x03002960`, calls native sprite renderer
`0x080075AC` for each node and follows the node's `+4` next pointer. It does not
clear the queue. The original body preserves r4 and its caller return address.

The first eight bytes, ROM offset `0x8B18`, are exactly:

```text
10 b5 06 48 04 68 00 2c
```

The proposed entry replacement is an eight-byte absolute Thumb jump:

```text
ldr r0, [pc, #0]
bx  r0
.word EnemyHpFrameBridge | 1
```

The entry takes no arguments; its first original instruction sequence would
overwrite r0 before reading it. Thus the absolute jump's use of r0 does not
discard a native input. `engine/enemy_hp_bridge.s` replays the entire small queue
walk, preserving r4 and the caller return address, then calls `HealthbarDraw()`
once before returning. It leaves native nodes, links and queue accounting
unchanged. The overlay consumes additional OAM/tile/DMA capacity through the
same per-frame allocator; the renderer must check those limits before writing.

The actual frame-service caller at `0x08001208` invokes this queue walker,
then calls `0x0800086C` before setting the VBlank-transfer-ready flag. Thus the
new drawing call runs while the frame's OAM/tile/DMA work is still being built,
not after a hardware upload.

The bridge's two native bindings are fixed JP literals, not portable interfaces.
Installing it requires exact input-hash and original-byte checks. The known
existing repair code at ROM `0x1000000..0x1000028` and
`0x1000040..0x1000060` must remain intact.

## ABI checks applied to the prototype

The original frame-service caller saves two registers and subtracts another
four bytes from its stack. The bridge preserves the original stack for the
native renderer, then temporarily rounds SP down to an eight-byte boundary only
for the Clang `HealthbarDraw` call. Its saved native SP is held in r4, which the
C callee must preserve, then restored exactly before the native return sequence.

Native C imports are implemented as actual Thumb function symbols in the
assembly bridge, with explicit `BX` tail calls to the original addresses. The
four-argument projection shim preserves r3 and r4. This avoids an observed bad
linker outcome from absolute NOTYPE native symbols: an ARM `LDR pc` veneer to an
odd Thumb address, which is not an ARM7TDMI interworking sequence. The earlier
candidate using those veneers was rejected during static review.
