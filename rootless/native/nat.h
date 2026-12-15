// IPv4 address translation between the TUN address and the LAN address.
//
// Why: Android assigns the VPN address to tun0. Linux answers ARP for any local
// address on every interface (arp_ignore=0), so when Wi-Fi is connected to the
// same LAN, wlan0 also answers ARP for the bridge's LAN address. The router's
// neighbour entry then flips between the USB adapter and Wi-Fi, and traffic that
// lands on wlan0 is dropped. Giving tun0 an address outside the LAN and
// translating here means only the bridge answers ARP for the LAN address.
//
// Self-contained (no JNI, no Android headers) so it can be unit-tested on a host.
#pragma once
#include <cstdint>

namespace nat {
inline uint16_t get16(const uint8_t*b){return uint16_t(uint16_t(b[0])<<8|b[1]);}
inline uint32_t get32(const uint8_t*b){return uint32_t(get16(b))<<16|get16(b+2);}
inline void put16(uint8_t*b,uint16_t n){b[0]=uint8_t(n>>8);b[1]=uint8_t(n);}
inline void put32(uint8_t*b,uint32_t n){put16(b,uint16_t(n>>16));put16(b+2,uint16_t(n));}

// RFC 1624 incremental update of a ones-complement checksum when a 32-bit field changes.
inline uint16_t adjust(uint16_t sum,uint32_t from,uint32_t to){
 uint32_t s=uint16_t(~sum);s+=uint16_t(~(from>>16));s+=uint16_t(~(from&0xffff));s+=to>>16;s+=to&0xffff;
 while(s>>16){s=(s&0xffff)+(s>>16);}
 return uint16_t(~s);
}

// Rewrites the IPv4 address at header offset 12 (source) or 16 (destination) of packet p
// (len bytes, starting at the IP header) from `from` to `to`. Fixes the IP header checksum
// and, in first fragments, the TCP/UDP checksum (pseudo-header). A zero UDP checksum
// ("none") stays zero. Callers check that the field currently equals `from`.
inline void addr(uint8_t*p,int len,int off,uint32_t from,uint32_t to){
 int ihl=(p[0]&15)*4;if(ihl<20||len<ihl)return;
 put32(p+off,to);put16(p+10,adjust(get16(p+10),from,to));
 if(get16(p+6)&0x1fff)return;
 if(p[9]==6&&len>=ihl+18)put16(p+ihl+16,adjust(get16(p+ihl+16),from,to));
 else if(p[9]==17&&len>=ihl+8){uint16_t c=get16(p+ihl+6);if(c){c=adjust(c,from,to);put16(p+ihl+6,c?c:0xffff);}}
}

// ICMP errors (unreachable, source quench, redirect, time exceeded, parameter problem)
// quote the original IP header. Rewrites the quoted address at inner offset 12/16 and the
// quoted header checksum, so the kernel can match errors such as "fragmentation needed" to
// the right socket. Both changes cancel out in the ones-complement sum, so the ICMP checksum
// stays valid without recomputing it. Other ICMP messages (echo etc.) are left untouched.
inline void icmpInner(uint8_t*p,int len,int innerOff,uint32_t from,uint32_t to){
 int ihl=(p[0]&15)*4;if(p[9]!=1||(get16(p+6)&0x1fff)||len<ihl+8+20)return;
 unsigned type=p[ihl];if(type!=3&&type!=4&&type!=5&&type!=11&&type!=12)return;
 uint8_t*in=p+ihl+8;int iihl=(in[0]&15)*4;if((in[0]>>4)!=4||iihl<20||len<ihl+8+iihl||get32(in+innerOff)!=from)return;
 put32(in+innerOff,to);put16(in+10,adjust(get16(in+10),from,to));
}
}
