// SCIENCE-01/06. Stationary Schwarzschild transfer through a prescribed Gaussian column.
// The observer, rotation and screen conventions are those of the C200 study.
#include <cmath>
#include <vector>
#include <algorithm>
#include <iostream>
#include <iomanip>
#include <array>
#include <cstdlib>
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
constexpr double norm=1+2.06*2/3;
struct Beam{
 V plane,es,vol;
 double cp=0,ce=0,depth=0,moment=0,muz=0,height=0,occ=0,wall=0;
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
  if(distance(l)<=0&&radial){b.ce=1;return;}
  if(distance(r)>0)return;
  for(int j=0;j<32;j++){auto a=at(.5*(l.phase+r.phase));if(distance(a)>0)l=a;else r=a;}
  double rho=1/r.inv;m.at(rho,slot);
  double slope=(m.a[slot+1].face-m.a[slot].face)/(m.r[slot+1]-m.r[slot]);
  double d=mu(r,slope,(r.c>0?1:-1));
  if(d<0&&abs(r.c)<1e-12)d=-d;
  if(d < -1.e-6 || d>1.000001)throw runtime_error("face cosine");
  b.ce=1;b.es=m.color(rho,g(r,rho),rgb)*((1+2.06*d)/norm);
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
  if(factor){k+=factor*a.ff*2/sqrt(pi)*exp(-z*z);t+=factor*a.ff*erfc(z);}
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
   V value=m.color(a.rho,a.g,rgb)*(weight*(1+2.06*a.tau)/norm);
   b.vol=b.vol+value;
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
     b.cp=1;b.muz=d;
     b.plane=m.color(rho,g(a,rho),rgb)*((1+2.06*d)/norm);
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
struct Total{
 // values integrate dOmega/(4 pi)
 array<double,19> a{};
 void add(const Beam& b,double w){
  double y=b.vol.y,p=b.plane.y,e=b.es.y;
  double q[]={p,e,y,b.cp,b.ce,b.occ,b.height,b.moment,b.wall,abs(y-e),abs(y-p),y*(!b.cp),max(0.,b.cp-b.occ),
              y*(b.muz<.25&&b.cp),b.height*(b.muz<.25&&b.cp),y*(b.muz>.65),b.height*(b.muz>.65),max(0.,b.occ-b.cp),abs(b.occ-b.ce)};
  for(int j=0;j<19;j++)a[j]+=q[j]*w;
 }
};
int main(int argc,char**argv){
 if(argc!=7){cerr<<"model.dat survey|map N steps_per_pi log_step ff_factor (then radii from stdin)\n";return 2;}
 Model m(argv[1]);bool map=string(argv[2])=="map";
 int N=stoi(argv[3]),B=stoi(argv[4]);double ds=stod(argv[5]),ff=stod(argv[6]),h=pi/B;
 if(N<4||N%4||B<16||ds<=0||ds>.2||ff<0)return 3;
 vector<double> grid;
 for(int i=1;grid.empty()||grid.back()<.31;i++)grid.push_back(.00006*sinh(i*ds));
 vector<double> full;for(auto it=grid.rbegin();it!=grid.rend();++it)full.push_back(-*it);
 full.push_back(0);full.insert(full.end(),grid.begin(),grid.end());
 double R;
 bool probe=string(argv[2])=="probe";
 if(!map)cout<<setprecision(16)<<"R,plane,es,volume,coverP,coverES,coverV,heightY,tauY,wall,absVE,absVP,newY,lessCover,grazingY,grazingH,highY,highH,moreCover,absCoverVE\n";
 while(cin>>R){
  double v=sqrt(2/R),stat=(3-R)*sqrt((R+6)/(R*R*R)),sq=27/(R*R);
  double crit=acos(clamp((stat-sq*v)/(1+sq*v*v),-1.,1.));
  double pa=0,pp=0;
  if(probe)cin>>pa>>pp;
  int rows=probe?1:(map?N*N/8:N);
  vector<Total> totals(map?0:N);
  vector<float> raster(map?size_t(N)*N/2*12:0);
  #pragma omp parallel for schedule(dynamic,8)
  for(int i=0;i<rows;i++){
   double t=(i+0.5)/N,alpha=R<=3?crit*(1-t*t*t):pi*t;
   int ix=i%(N/2),iy=i/(N/2);
   double lat=(.5-(iy+.5)/(N*.5))*pi,lon=((ix+.5)/N-.5)*2*pi;
   if(probe)alpha=pa;
   if(map)alpha=acos(-cos(lon)*cos(lat));
   double sa=sin(alpha),ca=cos(alpha),wt=sa*(R<=3?3*crit*t*t:pi)/(2*N*N);
   double E=1+v*ca,L=R*sa;
   if(E<=0||(map&&R<=3&&alpha>=crit))continue;
   vector<Orbit> orbit{{1/R,-(ca+v)/L}};
   for(int j=1;j<=12*B;j++){
    auto q=rk(orbit.back(),h);orbit.push_back(q);
    if((q.u<=0)||(q.u>=.5&&q.w>0)||(q.u<1./230&&q.w<0))break;
   }
   for(int j=0;j<(probe?1:(map?4:N));j++){
    double psi=probe?pp:2*pi*(j+.5)/N,cs=cos(psi),sn=sin(psi);
    size_t pixel=0;
    if(map){
     cs=(j%2?-1:1)*sin(lon)*cos(lat)/sa;sn=(j>=2?-1:1)*sin(lat)/sa;
     pixel=(size_t)(j>=2?N/2-1-iy:iy)*N+(j%2?N-1-ix:ix);
    }
    double np=nx*cs+ny*sn;
    Ray ray{m,orbit,h,E,L,L*(nx*sn-ny*cs),np,atan2(nz,-np),hypot(nz,np),map};
    Beam b=ray.integrate(full,ff);
    if(!map)totals[i].add(b,probe?1:wt);
    else{
     float* dst=&raster[12*pixel];
     for(auto val:{b.plane,b.es,b.vol}){*dst++=val.x;*dst++=val.y;*dst++=val.z;}
     *dst++=b.cp;*dst++=b.ce;*dst++=b.occ;
    }
   }
  }
  if(map){cout.write((const char*)raster.data(),sizeof(float)*raster.size());continue;}
  cout<<R;for(int k=0;k<19;k++){double sum=0;for(auto &t:totals)sum+=t.a[k];cout<<","<<sum;}cout<<endl;
 }
}
