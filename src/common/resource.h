#ifndef LBA_RESOURCE_H
#define LBA_RESOURCE_H
#include <stdint.h>
/* Locations are device-relative offsets, never portable CPU pointers. */
enum resource_store {RES_ROM,RES_SDRAM,RES_PROGRAM,RES_WORD,RES_CD,RES_EXTERNAL,RES_STORES};
enum resource_result {RES_OK,RES_RANGE,RES_STALE,RES_OWNER,RES_DISABLED,RES_IO,RES_BUSY};
struct resource {uint32_t id,offset,length,generation;uint8_t store;};
struct resource_backend {
 uint32_t capacity;uint8_t enabled,writable;
 int (*read)(void *context,uint32_t offset,void *out,uint32_t bytes);
 int (*write)(void *context,uint32_t offset,const void *in,uint32_t bytes);
 void *context;
};
struct resource_request {
 struct resource source,destination;uint32_t source_offset,destination_offset,bytes,sequence;
 uint8_t active;
};
int resource_bounds(const struct resource *r,uint32_t offset,uint32_t bytes,uint32_t generation,
                    const struct resource_backend *b);
int resource_read(const struct resource *,uint32_t offset,void *out,uint32_t bytes,uint32_t generation,
                  const struct resource_backend backends[RES_STORES]);
int resource_begin(struct resource_request *,const struct resource *,const struct resource *,
                   uint32_t source_offset,uint32_t destination_offset,uint32_t bytes,uint32_t generation,
                   const struct resource_backend backends[RES_STORES]);
int resource_step(struct resource_request *,void *scratch,uint32_t scratch_bytes,uint32_t generation,
                  const struct resource_backend backends[RES_STORES]);
#endif
