.syntax unified
.cpu arm7tdmi
.thumb
.section .text.warehouse_browser_ui, "ax", %progbits
.align 2
.global WarehouseBrowserUiNativePrint
.type WarehouseBrowserUiNativePrint, %function
.thumb_func
WarehouseBrowserUiNativePrint:
    ldr r3, .Lnative_print
    bx r3
.align 2
.Lnative_print:
    .word 0x08019F31
.size WarehouseBrowserUiNativePrint, . - WarehouseBrowserUiNativePrint

.align 2
.global WarehouseBrowserInputBridge
.type WarehouseBrowserInputBridge, %function
.thumb_func
WarehouseBrowserInputBridge:
    push {r4, lr}
    mov r4, sp
    mov r0, sp
    movs r1, #7
    bics r0, r1
    mov sp, r0
    ldr r0, .Lmanager
    ldr r0, [r0]
#ifdef WAREHOUSE_BROWSER_WITH_GEAR
    bl SoulAccessoryBeforeInput
    ldr r0, .Lmanager
    ldr r0, [r0]
    bl SoulForgeBeforeInput
    ldr r0, .Lmanager
    ldr r0, [r0]
#endif
    bl WarehouseBrowserUiBeforeInput
    mov sp, r4
    bl .Loriginal_input
    mov r4, sp
    mov r0, sp
    movs r1, #7
    bics r0, r1
    mov sp, r0
    ldr r0, .Lmanager
    ldr r0, [r0]
#ifdef WAREHOUSE_BROWSER_WITH_GEAR
    bl SoulForgeAfterInput
    ldr r0, .Lmanager
    ldr r0, [r0]
    bl SoulAccessoryAfterInput
    ldr r0, .Lmanager
    ldr r0, [r0]
#endif
    bl WarehouseBrowserUiAfterInput
    mov sp, r4
    pop {r4}
    pop {r0}
    bx r0
.Loriginal_input:
    push {r4, r5, r6, r7, lr}
    mov r7, sl
    mov r6, r9
    mov r5, r8
    ldr r0, .Linput_continue
    bx r0
.align 2
.Linput_continue:
    .word 0x0807CA09
.size WarehouseBrowserInputBridge, . - WarehouseBrowserInputBridge

.align 2
.global WarehouseBrowserOpenBridge
.type WarehouseBrowserOpenBridge, %function
.thumb_func
WarehouseBrowserOpenBridge:
    push {r4, lr}
    /* Original staging copy receives the unchanged source pointer in r0. */
    bl .Lcopy_original
    mov r4, sp
    mov r0, sp
    movs r1, #7
    bics r0, r1
    mov sp, r0
    ldr r0, .Lmanager
    ldr r0, [r0]
    bl WarehouseBrowserOpen
    bl WarehouseBrowserUiState
    cmp r0, #0
    beq .Lopen_no_timer
    movs r1, #60
    str r1, [r0]
.Lopen_no_timer:
    mov sp, r4
    pop {r4}
    pop {r0}
    mov lr, r0
    ldr r3, .Lopen_continue
    bx r3
.Lcopy_original:
    ldr r3, .Lnative_copy
    bx r3
.align 2
.Lnative_copy:
    .word 0x08085431
.Lopen_continue:
    .word 0x08083385
.size WarehouseBrowserOpenBridge, . - WarehouseBrowserOpenBridge

.align 2
.global WarehouseBrowserCloseBridge
.type WarehouseBrowserCloseBridge, %function
.thumb_func
WarehouseBrowserCloseBridge:
    push {r4, lr}
    mov r4, sp
    mov r0, sp
    movs r1, #7
    bics r0, r1
    mov sp, r0
    ldr r0, .Lmanager
    ldr r0, [r0]
    bl WarehouseBrowserClose
    mov sp, r4
    pop {r4}
    pop {r0}
    mov lr, r0
    /* Replay exactly the native first eight bytes of bank copyback. */
    ldr r2, .Lcharacter
    ldr r0, [r2]
    adds r0, #0x72
    ldrh r0, [r0]
    ldr r3, .Lclose_continue
    bx r3
.align 2
.Lcharacter:
    .word 0x03003580
.Lclose_continue:
    .word 0x080838B1
.Lmanager:
    .word 0x03006500
.size WarehouseBrowserCloseBridge, . - WarehouseBrowserCloseBridge

.align 2
.global WarehouseBrowserUiNativeRows
.type WarehouseBrowserUiNativeRows, %function
.thumb_func
WarehouseBrowserUiNativeRows:
    ldr r3, .Lnative_rows
    bx r3
.align 2
.Lnative_rows:
    .word 0x0801A23D
.size WarehouseBrowserUiNativeRows, . - WarehouseBrowserUiNativeRows

.align 2
.global WarehouseBrowserDrawPostBridge
.type WarehouseBrowserDrawPostBridge, %function
.thumb_func
WarehouseBrowserDrawPostBridge:
    push {r4, lr}
    mov r4, sp
    mov r0, sp
    movs r1, #7
    bics r0, r1
    mov sp, r0
    ldr r0, .Ldraw_manager
    ldr r0, [r0]
    bl WarehouseBrowserUiDrawPost
    mov sp, r4
    bl .Lnative_yield_call
    pop {r4}
    pop {r0}
    mov lr, r0
    /* Replay the two native loads following the original Yield. */
    ldr r5, .Ldraw_manager
    ldr r0, [r5]
    ldr r3, .Ldraw_continue
    bx r3
.Lnative_yield_call:
    ldr r3, .Lnative_yield
    bx r3
.align 2
.Lnative_yield:
    .word 0x080003F1
.Ldraw_manager:
    .word 0x03006500
.Ldraw_continue:
    .word 0x08083701
.size WarehouseBrowserDrawPostBridge, . - WarehouseBrowserDrawPostBridge
