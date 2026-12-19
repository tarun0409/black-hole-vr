// SCIENCE-01/07. The SCIENCE-01/06 tracer (tools/science06/atmosphere.cpp) extended to carry two source basis integrals.
// Stationary Schwarzschild transfer through a prescribed Gaussian column; observer, rotation and screen conventions of C200.
//
// For a linear source family with fixed extinction and trajectories, every slope b follows from two integrals:
//   face (plane or depth-one surface):  A = Y(gT),            B = A * mu (the emission cosine);  I_b = (A + b B) / (1 + 2b/3)
//   volume:  A = sum Y(gT) w,  B = sum Y(gT) w tau_vertical, with the same exponential linear-source weights w;  same I_b.
// A direct evaluation at one slope (argument slopeD) runs alongside on the same quadrature; at slopeD = 2.06 with ffmode 0 it is
// the /06 tracer's arithmetic. Changes from /06 are marked "07:".
#include <cmath>
#include <vector>
#include <algorithm>
#include <iostream>
#include <iomanip>
#include <array>
#include <cstdlib>
#include <cstdint>
using namespace std;
constexpr double pi=3.14159265358979323846;
constexpr double nz=0.374606593415912; // cos(68 deg)
const double nx=sin(8*pi/180)*sin(68*pi/180),ny=cos(8*pi/180)*sin(68*pi/180);
struct Orbit{double u,w;};
inline double acc(double u){return 3*u*u-u;}
inline Orbit rk(Orbit q,double h){
 double a=acc(q.u),v2=q.w+0.5*h*a,b=acc(q.u+0.5*h*q.w);
 double v3=q.w+0.5*h*b,c=acc(q.u+0.5*h*v2);
 double v4=q.w+h*c,d=acc(q.u+h*v3);
 return {q.u+h/6*(q.w+2*(v2+v3)+v4),q.w+h/6*(a+2*(b+c)+d)};
}
double flux(double r){
 double x=sqrt(r),a=sqrt(6.),s=sqrt(3.);
 return max(0.,3/(8*pi)/(r*r*x*(r-3))*(x-a+s*0.5*log((x+s)*(a-s)/((x-s)*(a+s)))));
}
#include <fstream>
#include <string>
#include <stdexcept>
#include <cassert>
struct V {
 double x=0,y=0,z=0;
 V operator*(double a)const{return {x*a,y*a,z*a};}
 V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
};
struct Atmos{double H,es,face,ff;};
struct Model {
 vector<double> r;
 vector<Atmos> a;
 vector<V> table;
 double peak,t0,step;
 explicit Model(const char* path){
  ifstream in(path);int n;
  if(!(in>>n>>peak)||n<2)throw runtime_error("model");
  for(int i=0;i<n;i++){
   double x; Atmos b; in>>x>>b.H>>b.es>>b.face>>b.ff;
   r.push_back(x);a.push_back(b);
  }
  in>>n>>t0>>step;table.resize(n);
  for(auto& b:table)in>>b.x>>b.y>>b.z;
  if(!in||r.front()>6.001||r.back()<200)throw runtime_error("incomplete table");
 }
 Atmos at(double x,int &j) const{
  if(x<r[0]){j=0;return {0,0,0,0};}
  if(j<0||x<r[j]||x>r[j+1])j=int(upper_bound(r.begin(),r.end(),x)-r.begin())-1;
  auto l=a[j],h=a[j+1];double f=(x-r[j])/(r[j+1]-r[j]);
  return {l.H+f*(h.H-l.H),l.es+f*(h.es-l.es),l.face+f*(h.face-l.face),l.ff+f*(h.ff-l.ff)};
 }
 V color(double rho,double g,bool rgb)const{
  double t=29225*g*sqrt(sqrt(flux(rho)/peak));
  if(t<=200)return {};
  double f=(log(t)-t0)/step; int k=int(f);
  assert(k>=0&&k+1<int(table.size()));
  auto l=table[k],h=table[k+1]; f-=k;
  return {rgb?exp(l.x+f*(h.x-l.x)):0,exp(l.y+f*(h.y-l.y)),rgb?exp(l.z+f*(h.z-l.z)):0};
 }
};
// 07: the direct slope and its normalisation are run-time settings (were the constants 2.06 and 1 + 2.06*2/3).
static double slopeD=2.06, normD=1+2.06*2/3;
static int ffmode=0;   // 07: 0 = /06 coupling (free-free in extinction and in the source depth), 1 = extinction only
struct Beam{
 V plane,es,vol;                 // direct evaluation at slopeD
 V pA,pB,eA,eB,vA,vB;            // 07: basis integrals
 double cp=0,ce=0,depth=0,moment=0,muz=0,height=0,occ=0,wall=0;
 double mue=-1,rhop=0,rhoe=0,dark=0;   // 07: surface cosine, emission radii, dark radial entry into the surface
 double cover()const{return 1-exp(-depth);}
};
struct Location{double phase,u,w,c,st,inv;};
struct Layer{double k=0,tau=0,z=0,rho=0,g=1;};
struct Ray{
 const Model& m;
 const vector<Orbit>& path;
 double h,E,L,Lz,np,root,amp;
 bool rgb;
 int slot=-1;

 Location at(double ph)const{
  int k=clamp(int(ph/h),0,int(path.size())-2);
  auto a=rk(path[k],ph-k*h);double c=nz*cos(ph)+np*sin(ph);
  double st=sqrt(max(1.e-28,1-c*c));return {ph,a.u,a.w,c,st,a.u/st};
 }
 Location boundary(Location l,Location r,double target)const{
  bool inc=r.inv>l.inv;
  for(int i=0;i<34;i++){
   auto a=at((l.phase+r.phase)*.5);
   if((a.inv<target)==inc)l=a;else r=a;
  }
  return at((l.phase+r.phase)*.5);
 }
 double g(const Location&a,double rho)const{
  return sqrt(1-2*a.u-1/rho)/(E-Lz/(rho*sqrt(rho)));
 }
 double mu(const Location&a,double slope,int sign)const{
  double fr=sign*a.c-slope*a.st,ft=-sign*a.st-slope*a.c;
  double cp=np*cos(a.phase)-nz*sin(a.phase);
  return g(a,1/a.inv)*L*(a.w*fr+cp/a.st*ft*a.u)/sqrt((1-2*a.u)*fr*fr+ft*ft);
 }
 double distance(Location a){
  double rho=1/a.inv;
  return abs(a.c)/a.u-m.at(rho,slot).face;
 }
 void surface(Beam&b,Location l,Location r,bool radial){
  if(b.ce)return;
  // 07: entering the annulus through its inner or outer cylinder already inside |z| <= face: the surface model has no lit
  // face there, so the ray stops on an opaque unlit wall (as in /06); flagged.
  if(distance(l)<=0&&radial){b.ce=1;b.dark=1;b.rhoe=1/l.inv;return;}
  if(distance(r)>0)return;
  for(int j=0;j<32;j++){auto a=at(.5*(l.phase+r.phase));if(distance(a)>0)l=a;else r=a;}
  double rho=1/r.inv;m.at(rho,slot);
  double slope=(m.a[slot+1].face-m.a[slot].face)/(m.r[slot+1]-m.r[slot]);
  double d=mu(r,slope,(r.c>0?1:-1));
  if(d<0&&abs(r.c)<1e-12)d=-d;
  if(d < -1.e-6 || d>1.000001)throw runtime_error("face cosine");
  b.ce=1;
  V c=m.color(rho,g(r,rho),rgb);
  b.es=c*((1+slopeD*d)/normD);
  b.eA=c;b.eB=c*d;b.mue=d;b.rhoe=rho;   // 07
 }
 Layer layer(Location v,double factor){
  double rho=1/v.inv;
  auto a=m.at(rho,slot);
  if(a.H==0)return {};
  double z=abs(v.c)/(v.u*a.H);
  if(z>9)return {};
  double gf=g(v,rho);
  // d tau/d phi = alpha' * ds'/d phi, ds'/d phi = r^2/(L g).
  double k=a.es*sqrt(2/pi)*exp(-.5*z*z);
  double t=a.es*erfc(z/sqrt(2.0));
  if(factor){k+=factor*a.ff*2/sqrt(pi)*exp(-z*z);if(ffmode==0)t+=factor*a.ff*erfc(z);}   // 07: ffmode
  return {k/(v.u*v.u*L*gf*a.H),t,z,rho,gf};
 }
 // Piecewise linear source in line-of-sight optical depth with exact exponential weights.
 void advance(Beam& b,Layer l,Layer r,double width){
  if(l.k+r.k==0)return;
  double dt=width*.5*(l.k+r.k);
  if(l.k>0&&r.k>0&&abs(l.k-r.k)>1.e-5*(l.k+r.k))
   {
   dt=width*(r.k-l.k)/log(r.k/l.k);
   // The chord of -z^2/2 lies below that quadratic. Leading correction
   // to the log-linear integral for a resolved Gaussian. Test by halving ds.
   if( abs(l.z-r.z)<.5)dt*=1+pow(l.z-r.z,2)/12;
  }
  double q=exp(-b.depth);
  b.depth+=dt;
  if(dt<1.e-13)return;
  double w=-expm1(-dt);
  double v=dt<1.e-4?dt*(.5-dt*(1./3-dt*.125)):w/dt-exp(-dt);
  double wl=q*(w-v),wr=q*v;
  auto add=[&](const Layer& a,double weight){
   if(a.k==0||weight<1.e-14)return;
   V c=m.color(a.rho,a.g,rgb);
   V value=c*(weight*(1+slopeD*a.tau)/normD);
   b.vol=b.vol+value;
   b.vA=b.vA+c*weight;b.vB=b.vB+c*(weight*a.tau);   // 07: the same weights for both basis integrals
   b.height+=a.z*value.y;b.moment+=a.tau*value.y;
  };
  add(l,wl);add(r,wr);
 }
 Beam integrate(const vector<double>& grid,double factor){

  Beam b;
  double end=(path.size()-1)*h;
  for(double mid=root;mid-.31<end;mid+=pi){
   if(!b.cp&&mid<=end){
    auto a=at(mid);
    if(a.u>=1./200&&a.u<=1./6){
     double rho=1/a.u, d=abs(mu(a,0,1));
     b.cp=1;b.muz=d;b.rhop=rho;
     V c=m.color(rho,g(a,rho),rgb);
     b.plane=c*((1+slopeD*d)/normD);
     b.pA=c;b.pB=c*d;   // 07
    }
   }
   // z/rho falls below 9 H/rho only inside this angular interval.
   if(b.ce&&b.depth>22){if(b.cp)break;else continue;}
   double span=asin(min(1.,.103/amp));
   if(mid-span>=end)continue;
   int start=lower_bound(grid.begin(),grid.end(),max(-span,-mid))-grid.begin();
   start=max(0,start-1);
   auto prev=at(max(0.,mid+grid[start]));
   bool cached=false;Layer last;
   for(int i=start+1;i<int(grid.size())&&prev.phase<end&&prev.phase<mid+span;i++){
    if(b.ce&&b.depth>22)break;
    auto next=at(min(end,mid+grid[i]));
    auto l=prev,r=next;prev=next;
    constexpr double minv=1./200,maxv=1./6;
    if(max(l.inv,r.inv)<minv||min(l.inv,r.inv)>maxv){cached=false;continue;}
    bool fromOuter=l.inv<minv, fromInner=l.inv>maxv;
    if(fromOuter||fromInner)l=boundary(l,r,fromOuter?minv:maxv);
    if(r.inv<minv||r.inv>maxv)r=boundary(l,r,r.inv<minv?minv:maxv);
    if(!b.ce)surface(b,l,r,fromOuter||fromInner);
    if(b.depth>22)continue;
    Layer left=(cached&&!fromInner&&!fromOuter)?last:layer(l,factor);
    if(fromOuter&&left.tau>=1){b.wall=exp(-b.depth);b.depth=40;continue;}
    last=layer(r,factor);cached=true;
    advance(b,left,last,r.phase-l.phase);
   }
  }
  b.occ=b.cover();
  return b;
 }
};
// 07: deterministic per-ray uniform numbers for stratified jitter (splitmix64), independent of thread scheduling.
inline double unit(uint64_t x){
 x+=0x9E3779B97F4A7C15ull;x=(x^(x>>30))*0xBF58476D1CE4E5B9ull;x=(x^(x>>27))*0x94D049BB133111EBull;x^=x>>31;
 return (x>>11)*(1.0/9007199254740992.0);
}
// 07: per-ray record of the "rays" mode, float64.
constexpr int FIELDS=24;
// i j weight alpha psi | pA pB eA eB vA vB (Y) | plane es volume (direct Y) | cp ce occ | muz mue rhop rhoe | height wall dark
int main(int argc,char**argv){
 if(argc!=10){cerr<<"model.dat rays|map|probe N steps_per_pi log_step ff_factor ffmode slopeD offset (then R, or R alpha psi, from stdin)\n"
  "  offset in [0,1): t = (i + offset)/N, psi = 2 pi (j + offset)/N (0.5 is the /06 midpoint rule); offset < 0: stratified jitter, seed -offset\n";return 2;}
 Model m(argv[1]);string mode=argv[2];bool map=mode=="map",probe=mode=="probe";
 if(!map&&!probe&&mode!="rays")return 4;
 int N=stoi(argv[3]),B=stoi(argv[4]);double ds=stod(argv[5]),ff=stod(argv[6]),h=pi/B;
 ffmode=stoi(argv[7]);slopeD=stod(argv[8]);normD=1+2*slopeD/3;double off=stod(argv[9]);
 if(N<4||N%4||B<16||ds<=0||ds>.2||ff<0||(ffmode!=0&&ffmode!=1)||slopeD<0||off>=1)return 3;
 uint64_t seed=off<0?uint64_t(-off):0;
 vector<double> grid;
 for(int i=1;grid.empty()||grid.back()<.31;i++)grid.push_back(.00006*sinh(i*ds));
 vector<double> full;for(auto it=grid.rbegin();it!=grid.rend();++it)full.push_back(-*it);
 full.push_back(0);full.insert(full.end(),grid.begin(),grid.end());
 double R;
 if(probe)cout<<setprecision(17)<<"R,alpha,psi,pA,pB,eA,eB,vA,vB,plane,es,volume,cp,ce,occ,muz,mue,rhop,rhoe,height,wall,dark,depth\n";
 while(cin>>R){
  double v=sqrt(2/R),stat=(3-R)*sqrt((R+6)/(R*R*R)),sq=27/(R*R);
  double crit=acos(clamp((stat-sq*v)/(1+sq*v*v),-1.,1.));
  double pa=0,pp=0;
  if(probe)cin>>pa>>pp;
  int rows=probe?1:(map?N*N/8:N);
  int cols=probe?1:(map?4:N);
  vector<float> raster(map?size_t(N)*N/2*21:0);
  vector<double> rec(mode=="rays"?size_t(rows)*cols*FIELDS:0);
  vector<Beam> single(probe?1:0);
  #pragma omp parallel for schedule(dynamic,8)
  for(int i=0;i<rows;i++){
   double oi=off<0?unit(seed*0x100000001B3ull+uint64_t(i)*2654435761ull+0x51ull):off;
   double t=(i+oi)/N,alpha=R<=3?crit*(1-t*t*t):pi*t;
   int ix=i%(N/2),iy=i/(N/2);
   double lat=(.5-(iy+.5)/(N*.5))*pi,lon=((ix+.5)/N-.5)*2*pi;
   if(probe)alpha=pa;
   if(map)alpha=acos(-cos(lon)*cos(lat));
   double sa=sin(alpha),ca=cos(alpha),wt=sa*(R<=3?3*crit*t*t:pi)/(2*double(N)*N);
   double E=1+v*ca,L=R*sa;
   if(E<=0||(map&&R<=3&&alpha>=crit))continue;
   vector<Orbit> orbit{{1/R,-(ca+v)/L}};
   for(int j=1;j<=12*B;j++){
    auto q=rk(orbit.back(),h);orbit.push_back(q);
    if((q.u<=0)||(q.u>=.5&&q.w>0)||(q.u<1./230&&q.w<0))break;
   }
   for(int j=0;j<cols;j++){
    double oj=off<0?unit(seed*0x100000001B3ull+uint64_t(i)*2654435761ull+uint64_t(j)*40503ull+0x93ull):off;
    double psi=probe?pp:2*pi*(j+oj)/N,cs=cos(psi),sn=sin(psi);
    size_t pixel=0;
    if(map){
     cs=(j%2?-1:1)*sin(lon)*cos(lat)/sa;sn=(j>=2?-1:1)*sin(lat)/sa;
     pixel=(size_t)(j>=2?N/2-1-iy:iy)*N+(j%2?N-1-ix:ix);
    }
    double np=nx*cs+ny*sn;
    Ray ray{m,orbit,h,E,L,L*(nx*sn-ny*cs),np,atan2(nz,-np),hypot(nz,np),map};
    Beam b=ray.integrate(full,ff);
    if(probe){single[0]=b;continue;}
    if(map){
     float* dst=&raster[21*pixel];
     for(auto val:{b.pA,b.pB,b.eA,b.eB,b.vA,b.vB}){*dst++=float(val.x);*dst++=float(val.y);*dst++=float(val.z);}
     *dst++=float(b.cp);*dst++=float(b.ce);*dst++=float(b.occ);
    }else{
     double* d=&rec[(size_t(i)*cols+j)*FIELDS];
     double q[FIELDS]={double(i),double(j),wt,alpha,psi,b.pA.y,b.pB.y,b.eA.y,b.eB.y,b.vA.y,b.vB.y,b.plane.y,b.es.y,b.vol.y,
                       b.cp,b.ce,b.occ,b.muz,b.mue,b.rhop,b.rhoe,b.height,b.wall,b.dark};
     copy(q,q+FIELDS,d);
    }
   }
  }
  if(probe){
   auto&b=single[0];
   cout<<R<<","<<pa<<","<<pp;
   for(double x:{b.pA.y,b.pB.y,b.eA.y,b.eB.y,b.vA.y,b.vB.y,b.plane.y,b.es.y,b.vol.y,b.cp,b.ce,b.occ,b.muz,b.mue,b.rhop,b.rhoe,b.height,b.wall,b.dark,b.depth})
    cout<<","<<x;
   cout<<"\n";continue;
  }
  if(map){cout.write((const char*)raster.data(),sizeof(float)*raster.size());continue;}
  cout.write((const char*)rec.data(),sizeof(double)*rec.size());
 }
}
