/* Freestanding helpers emitted by GCC for aggregate copies/initialization. */
#include <stddef.h>
void *memcpy(void *restrict dst,const void *restrict src,size_t n) {
 unsigned char *d=dst;const unsigned char *s=src;while(n--)*d++=*s++;return dst;
}
void *memset(void *dst,int v,size_t n) {
 unsigned char *d=dst;while(n--)*d++=(unsigned char)v;return dst;
}
