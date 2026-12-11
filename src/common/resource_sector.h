#ifndef LBA_RESOURCE_SECTOR_H
#define LBA_RESOURCE_SECTOR_H
#include "resource.h"
#define RESOURCE_SECTOR_BYTES 2048u
/* Driver owns the scratch sector and performs its actual device/ownership
 * protocol. BUSY means no caller output/scratch retained across return. */
struct resource_disc {
 uint32_t first_lba,bytes;
 uint8_t *sector;
 int (*read_sector)(void *,uint32_t lba,uint8_t out[RESOURCE_SECTOR_BYTES]);
 void *context;
};
int resource_sector_read(void *,uint32_t,void *,uint32_t);
#endif
