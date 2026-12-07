/* Standalone AU2J shared-warehouse profile. All imports are typed Thumb
 * exports with explicit BX interworking for ARM7TDMI.
 */
.syntax unified
.cpu arm7tdmi
.thumb
.section .text.shared_warehouse, "ax", %progbits
.align 2
.global WarehouseBrowserSaveBridge
.type WarehouseBrowserSaveBridge, %function
.thumb_func
WarehouseBrowserSaveBridge:
    push {r4, lr}
    mov r4, sp
    mov r0, sp
    movs r1, #7
    bics r0, r1
    mov sp, r0
    bl WarehouseBrowserSave
    mov sp, r4
    pop {r4}
    pop {r3}
    bx r3
.size WarehouseBrowserSaveBridge, . - WarehouseBrowserSaveBridge

.align 2
.global WarehouseBrowserLoadBridge
.type WarehouseBrowserLoadBridge, %function
.thumb_func
WarehouseBrowserLoadBridge:
    push {r4, r5, lr}
    movs r5, r0
    mov r4, sp
    mov r0, sp
    movs r1, #7
    bics r0, r1
    mov sp, r0
.Lload_retry:
    movs r0, r5
    bl WarehouseBrowserLoad
#ifdef WAREHOUSE_BROWSER_LAZY_CONTEXT
    /* Native callers interpret zero as an empty slot. A temporary workspace
     * failure must never reach them as zero or as a fabricated valid record.
     * The C service releases all scratch before returning busy=2. Yield with
     * no workspace held, then retry, matching the native loading lifecycle.
     */
    cmp r0, #2
    bne .Lload_done
    bl WarehouseBrowserNativeYield
    b .Lload_retry
.Lload_done:
#endif
    mov sp, r4
    pop {r4, r5}
    pop {r3}
    bx r3
.size WarehouseBrowserLoadBridge, . - WarehouseBrowserLoadBridge

.macro NATIVE_THUMB name, address
.align 2
.global \name
.type \name, %function
.thumb_func
\name:
    ldr r3, 1f
    bx r3
.align 2
1:
    .word \address
.size \name, . - \name
.endm

NATIVE_THUMB WarehouseBrowserNativeAllocate, 0x08001495
NATIVE_THUMB WarehouseBrowserNativeFree, 0x08001539
NATIVE_THUMB WarehouseBrowserNativeYield, 0x080003F1
NATIVE_THUMB WarehouseBrowserNativeProgram, 0x08001B15
NATIVE_THUMB WarehouseBrowserNativeVerify, 0x08001B55

.align 2
.global WarehouseBrowserNativeRead
.type WarehouseBrowserNativeRead, %function
.thumb_func
WarehouseBrowserNativeRead:
    /* Read has four argument registers; preserve r3 (the byte count). */
    push {r4}
    ldr r4, .Lflash_read
    mov ip, r4
    pop {r4}
    bx ip
.align 2
.Lflash_read:
    .word 0x08001B05
.size WarehouseBrowserNativeRead, . - WarehouseBrowserNativeRead

.align 2
.global WarehouseBrowserCharacterBridge
.type WarehouseBrowserCharacterBridge, %function
.thumb_func
WarehouseBrowserCharacterBridge:
    push {r4,r5,lr}
    mov r4,sp
    mov r0,sp
    movs r1,#7
    bics r0,r1
    mov sp,r0
    bl WarehouseBrowserReset
    mov sp,r4
    bl .Lnative_character_init
    movs r5,r0
    mov r0,sp
    movs r1,#7
    bics r0,r1
    mov sp,r0
    bl WarehouseBrowserInitialize
    mov sp,r4
    movs r0,r5
    pop {r4,r5}
    pop {r3}
    bx r3
.Lnative_character_init:
    /* Displaced first eight bytes at08013214. */
    push {r4,r5,r6,r7,lr}
    mov r7,sl
    mov r6,r9
    mov r5,r8
    ldr r3,.Lcharacter_continue
    bx r3
.align 2
.Lcharacter_continue:
    .word 0x0801321D
.size WarehouseBrowserCharacterBridge,.-WarehouseBrowserCharacterBridge

/* Registry lease only; upload shadow after post-frame collision/budget checks. */
NATIVE_THUMB WarehouseBrowserNativePaletteAcquire, 0x08016845
NATIVE_THUMB WarehouseBrowserNativePaletteRelease, 0x0801690D
NATIVE_THUMB WarehouseBrowserNativeLoadPalette, 0x08000AF1
NATIVE_THUMB WarehouseBrowserNativeQueueCopy, 0x08001349

NATIVE_THUMB WarehouseBrowserNativeObjectPaletteAcquire, 0x0802844D
NATIVE_THUMB WarehouseBrowserNativeObjectPaletteRelease, 0x08028521
