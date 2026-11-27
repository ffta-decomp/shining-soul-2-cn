.syntax unified
.cpu arm7tdmi
.thumb
.section .text.warehouse_avatar, "ax", %progbits
.align 2
.global WarehouseAvatarNativeResolve
.type WarehouseAvatarNativeResolve, %function
.thumb_func
WarehouseAvatarNativeResolve:
    ldr r3, .Lmain_resource
    bx r3
.align 2
.Lmain_resource:
    .word 0x08006D99
.size WarehouseAvatarNativeResolve, . - WarehouseAvatarNativeResolve
