// Host test for native/nat.h. build.py compiles and runs it when a host C++ compiler is available.
#include "../../native/nat.h"
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <vector>
using namespace nat;
static int fails=0;
static uint16_t checksum(const uint8_t*p,int n){uint32_t s=0;for(int k=0;k+1<n;k+=2)s+=get16(p+k);if(n&1)s+=uint32_t(p[n-1])<<8;
 while(s>>16){s=(s&0xffff)+(s>>16);}
 return uint16_t(~s);}
static void check(bool c,const char*m){if(!c){std::printf("FAIL: %s\n",m);fails++;}}
static uint32_t ipv(int a,int b,int c,int d){return uint32_t(a)<<24|uint32_t(b)<<16|uint32_t(c)<<8|uint32_t(d);}
// Full TCP/UDP checksum including the pseudo-header; 0 means valid.
static uint16_t l4(const uint8_t*p,int len){int ihl=(p[0]&15)*4;std::vector<uint8_t>v(p+12,p+20);v.push_back(0);v.push_back(p[9]);
 int n=len-ihl;v.push_back(uint8_t(n>>8));v.push_back(uint8_t(n));v.insert(v.end(),p+ihl,p+len);return checksum(v.data(),int(v.size()));}
static std::vector<uint8_t> packet(int proto,int l4len,uint32_t src,uint32_t dst,uint16_t frag=0){
 std::vector<uint8_t>p(size_t(20+l4len));p[0]=0x45;put16(&p[2],uint16_t(p.size()));put16(&p[6],frag);p[8]=64;p[9]=uint8_t(proto);
 put32(&p[12],src);put32(&p[16],dst);for(size_t k=20;k<p.size();k++)p[k]=uint8_t(k*7+3);
 put16(&p[10],checksum(p.data(),20));
 if(proto==6&&!(frag&0x1fff)){put16(&p[36],0);put16(&p[36],l4(p.data(),int(p.size())));}
 if(proto==17&&!(frag&0x1fff)){put16(&p[26],0);uint16_t c=l4(p.data(),int(p.size()));put16(&p[26],c?c:0xffff);}
 return p;}
int main(){
 const uint32_t TUN=ipv(10,111,0,2),LAN=ipv(192,168,1,30),PEER=ipv(192,168,1,10),WEB=ipv(142,250,0,1);
 for(int n:{20,21,1440}){
  auto o=packet(6,n,TUN,WEB);addr(o.data(),int(o.size()),12,TUN,LAN);
  check(get32(&o[12])==LAN&&checksum(o.data(),20)==0&&l4(o.data(),int(o.size()))==0,"TCP outbound source");
  auto i=packet(6,n,PEER,LAN);addr(i.data(),int(i.size()),16,LAN,TUN);
  check(get32(&i[16])==TUN&&checksum(i.data(),20)==0&&l4(i.data(),int(i.size()))==0,"TCP inbound destination");}
 {auto p=packet(17,100,TUN,PEER);addr(p.data(),int(p.size()),12,TUN,LAN);
  check(checksum(p.data(),20)==0&&l4(p.data(),int(p.size()))==0&&get16(&p[26])!=0,"UDP checksum valid and non-zero");}
 {bool found=false;for(unsigned v=0;v<65536&&!found;v++){auto p=packet(17,10,TUN,PEER);put16(&p[28],uint16_t(v));put16(&p[26],0);
   uint16_t c=l4(p.data(),int(p.size()));if(!c)continue;put16(&p[26],c);if(adjust(c,TUN,LAN))continue;
   found=true;addr(p.data(),int(p.size()),12,TUN,LAN);check(get16(&p[26])==0xffff&&l4(p.data(),int(p.size()))==0,"UDP checksum that becomes zero is sent as 0xffff");}
  check(found,"UDP zero-result case constructed");}
 {auto p=packet(17,100,TUN,PEER);put16(&p[26],0);addr(p.data(),int(p.size()),12,TUN,LAN);
  check(get16(&p[26])==0&&checksum(p.data(),20)==0,"UDP zero checksum stays zero");}
 {auto p=packet(6,800,TUN,WEB,0x00b9);std::vector<uint8_t>body(p.begin()+20,p.end());addr(p.data(),int(p.size()),12,TUN,LAN);
  check(checksum(p.data(),20)==0&&std::equal(body.begin(),body.end(),p.begin()+20),"Later fragment: only the IP header changes");}
 {auto inner=packet(6,20,LAN,WEB);std::vector<uint8_t>p(20+8+28);p[0]=0x45;put16(&p[2],uint16_t(p.size()));p[8]=64;p[9]=1;
  put32(&p[12],ipv(192,168,1,1));put32(&p[16],LAN);p[20]=3;p[21]=4;std::memcpy(&p[28],inner.data(),28);
  put16(&p[10],checksum(p.data(),20));put16(&p[22],checksum(&p[20],int(p.size())-20));
  addr(p.data(),int(p.size()),16,LAN,TUN);icmpInner(p.data(),int(p.size()),12,LAN,TUN);
  check(get32(&p[16])==TUN&&get32(&p[28+12])==TUN&&checksum(p.data(),20)==0&&checksum(&p[28],20)==0&&checksum(&p[20],int(p.size())-20)==0,
   "ICMP error: outer destination and quoted source rewritten, all checksums valid");}
 {auto p=packet(1,40,PEER,LAN);p[20]=8;put16(&p[22],0);put16(&p[22],checksum(&p[20],40));std::vector<uint8_t>icmp(p.begin()+20,p.end());
  addr(p.data(),int(p.size()),16,LAN,TUN);icmpInner(p.data(),int(p.size()),12,LAN,TUN);
  check(std::equal(icmp.begin(),icmp.end(),p.begin()+20)&&checksum(p.data(),20)==0,"ICMP echo payload untouched");}
 {auto inner=packet(6,20,PEER,WEB);std::vector<uint8_t>p(20+8+28);p[0]=0x45;put16(&p[2],uint16_t(p.size()));p[8]=64;p[9]=1;
  put32(&p[12],ipv(192,168,1,1));put32(&p[16],LAN);p[20]=3;p[21]=4;std::memcpy(&p[28],inner.data(),28);auto before=p;
  icmpInner(p.data(),int(p.size()),12,LAN,TUN);check(p==before,"ICMP error quoting another host's packet untouched");}
 for(int type:{0,8}){auto look=packet(6,20,LAN,WEB);auto p=packet(1,8+28,PEER,LAN);p[20]=uint8_t(type);std::memcpy(&p[28],look.data(),28);
  put16(&p[22],0);put16(&p[22],checksum(&p[20],8+28));std::vector<uint8_t>icmp(p.begin()+20,p.end());
  icmpInner(p.data(),int(p.size()),12,LAN,TUN);check(std::equal(icmp.begin(),icmp.end(),p.begin()+20),"ICMP echo with a header-like payload untouched");}
 {auto p=packet(1,8,PEER,LAN);p[20]=3;auto before=p;icmpInner(p.data(),int(p.size()),12,LAN,TUN);
  check(p==before,"Truncated ICMP error ignored");}
 if(fails)return 1;
 std::printf("PASS: tun address translation (TCP, UDP, zero UDP checksum, fragments, ICMP errors)\n");return 0;}
