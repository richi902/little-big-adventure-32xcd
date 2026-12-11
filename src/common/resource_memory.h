#ifndef LBA_RESOURCE_MEMORY_H
#define LBA_RESOURCE_MEMORY_H
#include "resource.h"
/* Bind one CPU-visible window only. For banked/device stores provide a custom
 * callback instead. The owner predicate must include DMA/device quiescence. */
struct resource_window {volatile uint8_t *base;uint32_t bytes;int (*owned)(void *);void *owner_context;};
int resource_window_read(void *,uint32_t,void *,uint32_t);
int resource_window_write(void *,uint32_t,const void *,uint32_t);
#endif
