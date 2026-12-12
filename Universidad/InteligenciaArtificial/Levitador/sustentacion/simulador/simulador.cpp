// uso: host semilla "cmd1;cmd2;..."  -> imprime la salida serial. Cada comando corre hasta volver a loop().
#include FUENTE
Pl P;double T_us=0;std::mt19937 G,GA(7);std::string IN,OUT;Ser Serial;
static double U(double a,double b){return std::uniform_real_distribution<double>(a,b)(G);}
void avanzar(double us){T_us+=us;P.acc+=us;const double dt=.005;while(P.acc>=5000){P.acc-=5000;
 P.ef+=(P.pwm-P.ef)*dt/P.tv;double q=P.eq-15*min(max((P.h-24)/7,0.),1.);
 if(P.h<=0&&P.ef<q+50){P.v=0;continue;}
 P.v+=(P.kv*(P.ef-q)-P.v)*dt/P.tp;P.h+=P.v*dt;if(P.h<=0||P.h>=31){P.h=min(max(P.h,0.),31.);P.v=0;}}}
unsigned long pulseIn(int,int,unsigned long){double r=U(0,1),h;double g=std::normal_distribution<double>(0,.3)(G);
 if(r<.03){avanzar(6000);return 0;} if(r<.05)h=U(0,31);else h=min(max(P.h+g,0.),31.);
 unsigned long d=(unsigned long)((35-h)*2/.0343);avanzar(d);return d;}
int main(int c,char**v){int s=atoi(v[1]);G.seed(s);GA.seed(s+99);
 if(s>0){P.tv=U(.2,.5);P.tp=U(.15,.4);P.kv=U(.4,.8);P.eq=U(135,150);}
 setup();std::string a=v[2];size_t i=0;OUT.clear();
 while(i<a.size()){size_t j=a.find(';',i);if(j==std::string::npos)j=a.size();IN=a.substr(i,j-i)+"\n";i=j+1;loop();}
 fputs(OUT.c_str(),stdout);}
