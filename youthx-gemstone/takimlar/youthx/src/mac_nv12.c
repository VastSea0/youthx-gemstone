// Gemstone only. Video-range NV12 to RGB with a centered 16:9 crop and
// 2x2 area filtering, preserving the native 320x180 model coordinates.
#include <stdint.h>

static inline uint8_t clip(int value) {
    return value < 0 ? 0 : value > 255 ? 255 : (uint8_t)value;
}

void mac_nv12_rgb(const uint8_t *restrict frame, uint8_t *restrict rgb) {
    for (int y=0; y<180; ++y) {
        const uint8_t *row = frame + (60 + 2*y)*640;
        const uint8_t *uv = frame + 640*480 + (30+y)*640;
        for (int x=0; x<640; x+=2) {
            int luma = (row[x] + row[x+1] + row[x+640] + row[x+641] + 2)/4;
            int c = 298*(luma - 16) + 128;
            int u = uv[x] - 128, v = uv[x+1] - 128;
            *rgb++ = clip((c + 409*v) >> 8);
            *rgb++ = clip((c - 100*u - 208*v) >> 8);
            *rgb++ = clip((c + 516*u) >> 8);
        }
    }
}
