#pragma once
#include "Arduino.h"
struct Preferences{std::map<std::string,std::string>m;void begin(const char*){}
 void putBytes(const char*k,const void*p,size_t n){m[k]=std::string((const char*)p,n);}size_t getBytesLength(const char*k){return m[k].size();}
 void getBytes(const char*k,void*p,size_t n){memcpy(p,m[k].data(),n);}void putFloat(const char*k,float f){putBytes(k,&f,4);}
 float getFloat(const char*k,float d){if(m[k].size()!=4)return d;float f;memcpy(&f,m[k].data(),4);return f;}};
