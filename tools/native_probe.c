/* Isolated command-driven mGBA probe. The emulator is an external dependency. */
#include <mgba/core/core.h>
#include <mgba/core/log.h>
#include <mgba/core/serialize.h>
#include <mgba/internal/arm/arm.h>
#include <mgba/internal/gba/gba.h>
#include <mgba/internal/gba/savedata.h>
#include <mgba-util/vfs.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static struct mCore *core;
static color_t pixels[240 * 160];
static unsigned frames;
static uint32_t watches[32];
static unsigned watch_count;

static void quiet_log(struct mLogger *logger, int category, enum mLogLevel level,
                      const char *format, va_list args) {
    (void) logger;
    if (level & (mLOG_FATAL | mLOG_ERROR)) {
        fprintf(stderr, "mGBA %s: ", mLogCategoryName(category));
        vfprintf(stderr, format, args); fputc('\n', stderr);
    }
}

static uint32_t pc(void) {
    struct ARMCore *cpu = core->cpu;
    return cpu->gprs[15] - (cpu->executionMode == MODE_THUMB ? 2 : 4);
}

static void regs(void) {
    struct ARMCore *cpu = core->cpu;
    printf("frame=%u pc=%08x cpsr=%08x", frames, pc(), cpu->cpsr.packed);
    for (unsigned i = 0; i < 15; ++i) printf(" r%u=%08x", i, cpu->gprs[i]);
    putchar('\n');
}

static int advance(unsigned count, unsigned keys) {
    if (count > 36000 || keys > 0x3ff) return 0;
    core->setKeys(core, keys);
    for (unsigned i = 0; i < count; ++i) {
        if (!watch_count) core->runFrame(core);
        else {
            unsigned before = core->frameCounter(core);
            unsigned steps = 0;
            while (core->frameCounter(core) == before && steps < 1000000) {
                for (unsigned j = 0; j < watch_count; ++j)
                    if (pc() == watches[j]) regs();
                core->step(core);
                ++steps;
            }
            if (core->frameCounter(core) == before) return 0;
        }
        ++frames;
    }
    return 1;
}

static int shot(const char *path) {
    FILE *f = fopen(path, "wbx");
    if (!f) return 0;
    fprintf(f, "P6\n240 160\n255\n");
    for (unsigned i = 0; i < 240 * 160; ++i) {
        unsigned value = pixels[i];
        fputc(value & 255, f); fputc((value >> 8) & 255, f);
        fputc((value >> 16) & 255, f);
    }
    return fclose(f) == 0;
}

/* Give the emulator a private memory-backed copy, never the input battery file. */
static struct VFile *battery_input(const char *path) {
    FILE *f = fopen(path, "rb");
    if (!f || fseek(f, 0, SEEK_END)) { if (f) fclose(f); return NULL; }
    long size = ftell(f);
    if (size <= 0 || size > 131072 || fseek(f, 0, SEEK_SET)) {
        fclose(f); return NULL;
    }
    void *data = malloc((size_t)size);
    if (!data || fread(data, 1, (size_t)size, f) != (size_t)size) {
        free(data); fclose(f); return NULL;
    }
    fclose(f);
    struct VFile *memory = VFileMemChunk(data, (size_t)size);
    free(data);
    return memory;
}

int main(int argc, char **argv) {
    if (argc != 2 && !(argc == 4 && !strcmp(argv[2], "--save-in"))) {
        fprintf(stderr, "usage: native-probe ROM [--save-in BATTERY] < commands\n"); return 2;
    }
    struct mLogger logger = { .log = quiet_log };
    mLogSetDefaultLogger(&logger);
    core = mCoreFind(argv[1]);
    if (!core || !core->init(core)) return 3;
    mCoreInitConfig(core, "ss2-isolated-probe");
    core->setVideoBuffer(core, pixels, 240);
    if (!mCoreLoadFile(core, argv[1])) return 4;
    if (argc == 4) {
        struct VFile *save = battery_input(argv[3]);
        if (!save || !core->loadSave(core, save)) return 13;
    }
    core->reset(core);
    setvbuf(stdout, NULL, _IOLBF, 0);
    char line[2048], op[32], path[1600];
    unsigned a, b;
    while (fgets(line, sizeof line, stdin)) {
        if (line[0] == '#' || sscanf(line, "%31s", op) != 1) continue;
        if (!strcmp(op, "quit")) break;
        if (!strcmp(op, "run") && sscanf(line, "%*s %u %x", &a, &b) == 2) {
            if (!advance(a, b)) return 5;
        } else if (!strcmp(op, "shot") && sscanf(line, "%*s %1599s", path) == 1) {
            if (!shot(path)) return 6;
        } else if (!strcmp(op, "dump") && sscanf(line, "%*s %x %x %1599s", &a, &b, path) == 3) {
            if (b > 0x200000 || a > UINT32_MAX - b) return 7;
            FILE *out = fopen(path, "wbx");
            if (!out) return 7;
            for (unsigned i = 0; i < b; ++i) fputc(core->busRead8(core, a + i), out);
            if (fclose(out)) return 7;
        } else if (!strcmp(op, "peek") && sscanf(line, "%*s %x %x", &a, &b) == 2) {
            if (b > 0x1000) return 7;
            printf("%08x ", a);
            for (unsigned i = 0; i < b; ++i) printf("%02x", core->busRead8(core, a + i));
            putchar('\n');
        } else if (!strcmp(op, "poke8") && sscanf(line, "%*s %x %x", &a, &b) == 2) {
            core->busWrite8(core, a, b);
        } else if (!strcmp(op, "poke16") && sscanf(line, "%*s %x %x", &a, &b) == 2) {
            core->busWrite16(core, a, b);
        } else if (!strcmp(op, "poke32") && sscanf(line, "%*s %x %x", &a, &b) == 2) {
            core->busWrite32(core, a, b);
        } else if (!strcmp(op, "savestate") && sscanf(line, "%*s %1599s", path) == 1) {
            struct VFile *out = VFileOpen(path, O_RDWR | O_CREAT | O_EXCL);
            if (!out || !mCoreSaveStateNamed(core, out, 0)) return 8;
            out->close(out);
        } else if (!strcmp(op, "loadstate") && sscanf(line, "%*s %1599s", path) == 1) {
            struct VFile *in = VFileOpen(path, O_RDONLY);
            if (!in || !mCoreLoadStateNamed(core, in, 0)) return 9;
            in->close(in);
        } else if (!strcmp(op, "save") && sscanf(line, "%*s %1599s", path) == 1) {
            struct VFile *out = VFileOpen(path, O_RDWR | O_CREAT | O_EXCL);
            if (!out || !GBASavedataClone(&((struct GBA *) core->board)->memory.savedata, out)) return 10;
            out->close(out);
        } else if (!strcmp(op, "watch") && sscanf(line, "%*s %x", &a) == 1) {
            if (watch_count == 32) return 11;
            watches[watch_count++] = a;
        } else if (!strcmp(op, "clear")) watch_count = 0;
        else if (!strcmp(op, "regs")) regs();
        else { fprintf(stderr, "invalid command: %s", line); return 12; }
    }
    core->deinit(core);
    return 0;
}
