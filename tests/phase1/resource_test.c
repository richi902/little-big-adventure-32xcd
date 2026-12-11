#include <assert.h>
#include <string.h>
#include "resource_memory.h"
#include "resource_sector.h"
static int read_sector(void *context,uint32_t lba,uint8_t out[2048]){(void)context;for(unsigned i=0;i<2048;i++)out[i]=(uint8_t)(lba+i);return RES_OK;}
static int owned(void *p){return *(int *)p;}
int main(void) {
 uint8_t memory[RES_STORES][64]={{0}},scratch[7];int owner=1;
 struct resource_window windows[RES_STORES];struct resource_backend b[RES_STORES];
 for(unsigned i=0;i<RES_STORES;i++){
  windows[i]=(struct resource_window){memory[i],64,owned,&owner};
  b[i]=(struct resource_backend){64,i!=RES_EXTERNAL,i!=RES_ROM&&i!=RES_CD,resource_window_read,resource_window_write,&windows[i]};
 }
 for(unsigned i=0;i<64;i++)memory[RES_ROM][i]=(uint8_t)(i^0x5a);
 struct resource rom={119,0,64,2,RES_ROM},word={119,0,64,2,RES_WORD};
 struct resource_request q={0};
 assert(resource_begin(&q,&rom,&word,0,0,64,2,b)==RES_OK);
 assert(resource_begin(&q,&rom,&word,0,0,64,2,b)==RES_BUSY);
 while(q.active)assert(resource_step(&q,scratch,sizeof scratch,2,b)==RES_OK);
 assert(memcmp(memory[RES_ROM],memory[RES_WORD],64)==0);
 assert(resource_read(&rom,63,scratch,2,2,b)==RES_RANGE);
 assert(resource_read(&rom,0,scratch,1,3,b)==RES_STALE);
 assert(resource_read(&rom,0,scratch,0,2,b)==RES_OK);
 rom.offset=0xfffffff0;assert(resource_read(&rom,0,scratch,7,2,b)==RES_RANGE);rom.offset=0;
 word.store=RES_EXTERNAL;assert(resource_begin(&q,&rom,&word,0,0,64,2,b)==RES_DISABLED);
 b[RES_EXTERNAL].enabled=1;
 assert(resource_begin(&q,&rom,&word,0,0,64,2,b)==RES_OK);
 owner=0;assert(resource_step(&q,scratch,7,2,b)==RES_OWNER);assert(!q.active);owner=1;
 assert(resource_begin(&q,&rom,&word,0,0,64,2,b)==RES_OK);
 assert(resource_step(&q,scratch,7,3,b)==RES_STALE);assert(!q.active);
 assert(resource_begin(&q,&rom,&rom,0,0,64,2,b)==RES_DISABLED);
 /* Invalid callback bounds cannot escape the declared physical window. */
 assert(resource_window_read(windows,63,scratch,2)==RES_RANGE);
 uint8_t sector[2048],cross[4];struct resource_disc disc={32,4096,sector,read_sector,0};
 assert(resource_sector_read(&disc,2046,cross,4)==RES_OK);
 assert(cross[0]==30&&cross[1]==31&&cross[2]==33&&cross[3]==34);
 assert(resource_sector_read(&disc,4095,cross,2)==RES_RANGE);
 q.active=1;q.source.store=255;assert(resource_step(&q,scratch,7,2,b)==RES_RANGE);
 return 0;
}
