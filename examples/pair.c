#include "framegate.h"
#include <stdio.h>

int main(void) {
    uint8_t a[6] = {0}, b[] = {0, 0, 10, 60, 0, 0};
    uint64_t cfg[] = {3, 2, 1, 3, 3, 0, 0, 3, 2, 10, 0, 0, 0};
    uint64_t out[5];
    if (fg_compare(a, 6, b, 6, cfg, 13, out, 5) != 1) return 1;
    printf("changed = %llu\n", (unsigned long long)out[0]);
    return !(out[0] == 1 && out[1] == 0 && out[2] == 1 && out[3] == 1 && out[4] == 1);
}
