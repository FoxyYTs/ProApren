#pragma once
#include <cstdio>
#include <cstdarg>
#include <cstring>
#include <cstdlib>
#include <cmath>
#include <string>
#include <algorithm>
#include <random>
#include <map>
#include <vector>
using std::min; using std::max;
#define HIGH 1
#define LOW 0
#define OUTPUT 1
#define INPUT 0
template<class T,class A,class B> T constrain(T x,A a,B b){return x<a?(T)a:(x>b?(T)b:x);}
// ---- planta: misma que scripts/simular_qlearning.py ----
struct Pl{double h=0,v=0,ef=0,eq=145,tv=.3,tp=.25,kv=.6;int pwm=0;double acc=0;};
extern Pl P; extern double T_us; extern std::mt19937 G,GA; extern std::string IN; extern std::string OUT;
void avanzar(double us);
inline unsigned long millis(){avanzar(20);return (unsigned long)(T_us/1000);}
inline void delay(unsigned long ms){avanzar(ms*1000.);}
inline void delayMicroseconds(int us){avanzar(us);}
inline void pinMode(int,int){} inline void digitalWrite(int,int){}
inline void analogWrite(int,int d){P.pwm=d;}
inline long random(long n){return std::uniform_int_distribution<long>(0,n-1)(GA);}
unsigned long pulseIn(int,int,unsigned long);
struct String{std::string s;String(const char*c=""):s(c){}String(std::string c):s(c){}
 String&operator+=(char c){s+=c;return*this;}size_t length()const{return s.size();}void trim(){}
 bool startsWith(const char*p)const{return s.rfind(p,0)==0;}String substring(int i)const{return s.substr(i);}
 int toInt()const{return atoi(s.c_str());}float toFloat()const{return atof(s.c_str());}bool operator==(const char*c)const{return s==c;}};
struct Ser{void begin(int){}int available(){return IN.size();}int read(){char c=IN[0];IN.erase(0,1);return c;}
 void println(const char*c=""){OUT+=c;OUT+="\n";}void print(const char*c){OUT+=c;}
 void printf(const char*f,...){char b[600];va_list a;va_start(a,f);vsnprintf(b,600,f,a);va_end(a);OUT+=b;}};
extern Ser Serial;
