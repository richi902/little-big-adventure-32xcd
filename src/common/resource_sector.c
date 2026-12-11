#include "resource_sector.h"
int resource_sector_read(void *context,uint32_t offset,void *out,uint32_t bytes) {
 struct resource_disc *d=context;
 if(offset>d->bytes||bytes>d->bytes-offset)return RES_RANGE;
 if(!d->sector||!d->read_sector)return RES_DISABLED;
 uint8_t *p=out;
 while(bytes) {
  uint32_t index=offset/RESOURCE_SECTOR_BYTES,skip=offset%RESOURCE_SECTOR_BYTES;
  if(index>UINT32_MAX-d->first_lba)return RES_RANGE;
  uint32_t n=RESOURCE_SECTOR_BYTES-skip;if(n>bytes)n=bytes;
  int e=d->read_sector(d->context,d->first_lba+index,d->sector);if(e)return e;
  for(uint32_t i=0;i<n;i++)p[i]=d->sector[skip+i];
  offset+=n;bytes-=n;p+=n;
 }
 return RES_OK;
}
