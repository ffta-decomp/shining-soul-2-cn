.syntax unified
.cpu arm7tdmi
.thumb
.section .text.item_stack,"ax",%progbits
.macro entry name
.global \name
.thumb_func
\name:
.endm
.macro native name,address
entry \name
    ldr r3,=\address
    bx r3
.endm
native StackNativeRemove,0x0807bd79
native StackSound,0x0805865d
native StackDivide,0x080b956d
native StackPrice,0x0805ae95
native StackFindField,0x0805d435
native StackFindEmptyBag,0x0805cfa1
native StackFunds,0x0805b0f1
native StackSpend,0x0807c015
native StackPlayer,0x080020f5
native StackFindDrop,0x0805b4cd
native StackSpawn,0x08066491
native StackQueueCopy,0x08001349

entry StackNumber
    push {r4}
    ldr r4,=0x0805fac1
    mov ip,r4
    pop {r4}
    bx ip

/* The retail task stacks sometimes have only word alignment. */
.macro align_stack
    mov r4,sp
    mov r3,sp
    movs r2,#7
    bics r3,r2
    mov sp,r3
.endm

entry StackAddHook
    push {r4,r5,lr}
    movs r5,r0
    align_stack
    bl StackTryAutoAdd
    mov sp,r4
    cmp r0,#0
    blt 1f
    pop {r4,r5,pc}
1:
    movs r0,r5
    pop {r4,r5}
    pop {r3}
    mov lr,r3
    /* Replay the displaced native prologue and its character literal. */
    push {r4-r7,lr}
    movs r7,r0
    ldrh r0,[r7]
    ldr r1,=0x030034e0
    ldr r3,=0x0805ab29
    bx r3

entry StackPickupSpaceHook
    /* Called inline with r4 holding the field record, whose item is at +10. */
    push {r4,lr}
    movs r0,r4
    adds r0,#16
    align_stack
    bl StackPickupRoom
    mov sp,r4
    pop {r4}
    pop {r3}
    mov lr,r3
    cmp r0,#0
    beq 1f
    ldr r3,=0x08068725
    bx r3
1:
    /* The original full-bag currency exception still starts here. */
    ldr r3,=0x0806870d
    bx r3

entry StackIconHook
    pop {r4}
    push {r0-r4,lr}
    mov r4,sp
    mov r0,sp
    movs r1,#7
    bics r0,r1
    mov sp,r0
    ldmia r4!,{r0-r3}
    bl StackIcon
    subs r4,#16
    mov sp,r4
    ldr r4,[sp,#20]
    mov lr,r4
    pop {r0-r4}
    add sp,#4
    push {r4-r7,lr}
    mov r7,sl
    mov r6,r9
    mov r5,r8
    push {r5-r7}
    sub sp,#40
    ldr r4,=0x0805fc8d
    bx r4

entry StackAmountDrawHook
    /* r2 points at the live manager. Preserve the stock money panel. */
    movs r0,r2
    adds r0,#244
    ldrh r0,[r0]
    cmp r0,#1
    beq 1f
    movs r0,r2
    adds r0,#232
    ldr r0,[r0]
    adds r0,#8
    ldr r3,=0x08080219
    bx r3
1:
    push {r4,lr}
    movs r0,r2
    align_stack
    bl StackDrawAmount
    mov sp,r4
    pop {r4}
    pop {r3}
    mov lr,r3
    ldr r3,=0x08080257
    bx r3

entry StackMenuCount
    push {r4,lr}
    align_stack
    ldrh r0,[r6,#2]
    movs r1,#0
    bl StackBagCount
    movs r2,r0
    mov sp,r4
    pop {r4}
    pop {r3}
    mov lr,r3
    ldr r3,=0x08080e99
    bx r3

entry StackFieldCount
    push {r4,lr}
    align_stack
    sub sp,#8
    mov r0,r8
    str r0,[sp]
    movs r0,r6
    mov r1,sp
    bl StackBagCount
    movs r7,r0
    ldr r0,[sp]
    mov r8,r0
    mov sp,r4
    pop {r4}
    pop {r3}
    mov lr,r3
    ldr r3,=0x080611b3
    bx r3

entry StackRemoveHook
    push {r4,lr}
    align_stack
    bl StackRemoveOne
    mov sp,r4
    pop {r4,pc}

.section .note.GNU-stack,"",%progbits
