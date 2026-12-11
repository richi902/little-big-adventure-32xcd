#include "resource_memory.h"
static int valid(struct resource_window *w,uint32_t offset,uint32_t bytes) {
 if(offset>w->bytes||bytes>w->bytes-offset)return RES_RANGE;
 if(w->owned&&!w->owned(w->owner_context))return RES_OWNER;
 return RES_OK;
}
int resource_window_read(void *context,uint32_t offset,void *out,uint32_t bytes) {
 struct resource_window *w=context;int e=valid(w,offset,bytes);if(e)return e;
 uint8_t *d=out;for(uint32_t i=0;i<bytes;i++)d[i]=w->base[offset+i];return RES_OK;
}
int resource_window_write(void *context,uint32_t offset,const void *in,uint32_t bytes) {
 struct resource_window *w=context;int e=valid(w,offset,bytes);if(e)return e;
 const uint8_t *s=in;for(uint32_t i=0;i<bytes;i++)w->base[offset+i]=s[i];return RES_OK;
}
