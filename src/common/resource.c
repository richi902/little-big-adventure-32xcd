#include "resource.h"
int resource_bounds(const struct resource *r,uint32_t o,uint32_t n,uint32_t g,const struct resource_backend *b) {
 if(r->generation!=g)return RES_STALE;
 if(!b->enabled)return RES_DISABLED;
 if(o>r->length||n>r->length-o||r->offset>b->capacity||r->length>b->capacity-r->offset)return RES_RANGE;
 return RES_OK;
}
int resource_read(const struct resource *r,uint32_t o,void *out,uint32_t n,uint32_t g,const struct resource_backend b[RES_STORES]) {
 if(r->store>=RES_STORES)return RES_RANGE;
 int e=resource_bounds(r,o,n,g,b+r->store);if(e)return e;
 if(!n)return RES_OK;
 if(!out||!b[r->store].read)return RES_IO;
 return b[r->store].read(b[r->store].context,r->offset+o,out,n);
}
int resource_begin(struct resource_request *q,const struct resource *s,const struct resource *d,uint32_t so,uint32_t doff,uint32_t n,uint32_t g,const struct resource_backend b[RES_STORES]) {
 if(q->active)return RES_BUSY;
 if(s->store>=RES_STORES||d->store>=RES_STORES)return RES_RANGE;
 int e=resource_bounds(s,so,n,g,b+s->store);if(e)return e;
 e=resource_bounds(d,doff,n,g,b+d->store);if(e)return e;
 if(!b[d->store].writable||!b[d->store].write)return RES_DISABLED;
 if(s->store==d->store&&n&&s->offset+so<d->offset+doff+n&&d->offset+doff<s->offset+so+n)return RES_RANGE;
 q->source=*s;q->destination=*d;q->source_offset=so;q->destination_offset=doff;q->bytes=n;
 ++q->sequence;q->active=n!=0;return RES_OK;
}
int resource_step(struct resource_request *q,void *tmp,uint32_t cap,uint32_t g,const struct resource_backend b[RES_STORES]) {
 if(!q->active)return RES_OK;
 if(q->source.store>=RES_STORES||q->destination.store>=RES_STORES){q->active=0;return RES_RANGE;}
 if(!cap||!tmp)return RES_RANGE;
 uint32_t n=q->bytes<cap?q->bytes:cap;
 int e=resource_bounds(&q->destination,q->destination_offset,n,g,b+q->destination.store);
 if(!e)e=resource_read(&q->source,q->source_offset,tmp,n,g,b);
 if(!e)e=b[q->destination.store].write(b[q->destination.store].context,q->destination.offset+q->destination_offset,tmp,n);
 if(e){if(e!=RES_BUSY)q->active=0;return e;}
 q->source_offset+=n;q->destination_offset+=n;q->bytes-=n;q->active=q->bytes!=0;return RES_OK;
}
