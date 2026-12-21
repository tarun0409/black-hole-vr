// SCIENCE-01/13. The SCIENCE-01/12 tracer (tools/science12/atmosphere12.cpp, unchanged) with one added option, marked "13:":
//   mapx=0       1: in map mode, append six floats per pixel after the 16 /08 channels: the plane's blackbody band value without the limb
//                factor and its angle moment (pA.y, pB.y), the plane radius (rhop), and the same for the E hit (eA.y, eB.y, rhoe). With these
//                the redshift and the emission angle of each subpixel follow exactly (g = Y^-1(A)/T(r), u = B/A), so an analysis can evaluate
//                any source spectrum at the same hits. The 16 channels are unchanged.
// SCIENCE-01/12. The SCIENCE-01/11 tracer (tools/science11/atmosphere11.cpp, unchanged) with one added mode, marked "12:":
//   vblend=2     between model rows, map s = |z|/H(r) monotonically to each row with both the midplane and the depth-one height anchored:
//                for s < F = face(r)/H(r), s_j = s + (f_j - F) phi(s/F), phi(u) = 3u^2 - 2u^3 (C1), or s_j = s f_j/F where that would not be
//                monotone (f_j < F/3); above the face s_j = s - F + f_j (f_j = face_j/H_j). k_j is multiplied by ds_j/ds, tau0 g and tau0 k are
//                blended with the row weights and divided by the interpolated tau0: g(0) = 1, k = -dg/ds and tau_es(face) = 1 exactly. Rows
//                without a face (tau0 <= 1) use s_j = s. vblend=1 (/11) clamps s_j at 0 and can lose or double-count column; kept as a control.
// SCIENCE-01/11. The SCIENCE-01/10 tracer (tools/science10/atmosphere10.cpp, unchanged) with one added option, marked "11:":
//   vblend=0     1: between model rows, blend the vertical depth tau0 g and the extinction tau0 k of the two rows at a fixed offset from each
//                row's own depth-one height (s_j = s - face(r)/H(r) + face_j/H_j), then divide by the interpolated tau0. tau_es is then exactly
//                1 on the interpolated E face (the face linear in r, as before), and k stays the x-derivative of g at fixed r. 0 keeps the /10
//                blending at fixed s, under which a thin skin puts the interpolated face at tau_es up to ~8 in 6-8 r_g (/10 solved table).
//                Rows with no face (tau0 <= 1) blend at fixed s.
// SCIENCE-01/10. The SCIENCE-01/09 edge-control tracer (tools/science09/atmosphere09.cpp, unchanged) with a tabulated vertical profile.
// Changes from /09 are marked "10:"; without vprof= the arithmetic is the /09 tracer's. Additional key=value options:
//   vprof=PATH   per model row, the shapes g(x) = tau_v/tau0 and k(x) = -dg/dx on x = z/H (tools/science10_structure.py table): the vertical
//                depth is tau0 g, the extinction per unit x tau0 k, the chord curvature kap = -d2 ln k/dx2. Between rows g and k are blended
//                linearly at fixed x (as tau0 and H are), so k stays the derivative of g. The depth-one face comes from the model table
//                (the profile's own heights, written by the same tool). Requires p = 2, unmatched. The cutoff and search window follow
//                the table's cutoff (cut = 9 keeps the /09 window exactly).
//   vsplit=0     1: split a segment at its phase midpoint, recursively up to vmaxd=12 levels, while |ln(k_r/k_l)| > vdl=0.5 or
//                |dx| sqrt(kap) > vdx=0.25 (resolves the steep skin of a supported profile; the depth-one hit is still found on the
//                original nodes)
// SCIENCE-01/09. The SCIENCE-01/08 variant tracer (tools/science08/atmosphere08.cpp, unchanged) with edge controls and edge diagnostics.
// Changes from /08 are marked "09:"; with the defaults (rin = 6, rout = 200, pad = 1, no source mask) P, E, V and the 44 /08 fields are
// the /08 tracer's arithmetic. Optional key=value arguments after the 16 /08 arguments:
//   rin=6 rout=200   the support of E and V (the plane P keeps 6..200: the common denominator); a displaced sharp edge keeps the /08 wall rules
//   pad=1            factor on the angular search window (z/r bound); the gas still ends at the profile cutoff
//   iwall=0         1: entering through the cylinder rho = rin at tau_v >= 1 is an opaque black wall, as at rout (control only)
//   srcin=0 srcout=0 source disabled (opacity kept) for rin <= rho < rin + srcin and rout - srcout < rho <= rout; an E hit there is dark
//   bins=PATH        rays mode: per ray, float32 attenuated V (CIE Y) in NB radial bins, then V emitted before the E hit, split at bin edges
// 09: rays and probe records add 20 fields from an ordered scan of the whole orbit (independent of the search window and of the depth cap):
//     per edge (inner rin, outer rout) the number of geometric crossings, of crossings inside the slab |z|/r <= 0.103 and inside the gas
//     (z/H below the profile cutoff), and for the first slab crossing |z|, direction (+1 outward), image order (midplane crossings before it),
//     foreground transmission and tau_v there; the number of midplane crossings inside the support and the transmission at the first.
//
// 08: vertical density  n(h) = tau0 p/(a Gamma(1/p)) exp(-(h/a)^p) per unit h, h the height variable (coordinate z, or proper length l
//     on the Schwarzschild time slice at fixed cylindrical radius); vertical depth tau_v(h) = tau0 Q(1/p, (h/a)^p).
//     a = H sqrt(Gamma(1/p)/Gamma(3/p)) keeps the one-sided column tau0 and the RMS height H; "matched" instead chooses a per radius so that
//     tau_v = 1 at the Gaussian depth-one height (undefined where tau0 < 1: there the RMS-normalised a is kept and the row is flagged).
//     p = 2 uses the /06 closed forms (erfc) and the /06 cutoff s = h/H > 9 exactly.
// 08: rotation aloft  0 cylindrical Omega = rho^-3/2 (/06, /07); 1 Keplerian at the spherical radius, r^-3/2; 2 constant specific angular
//     momentum on vertical lines, Omega = rho^-3/2 (1 - 2/r)/(1 - 2/rho); 3 bounded shear, Omega = rho^-3/2 (1 + eta (h/h1)^2), h1 the
//     Gaussian depth-one height (h/h1 capped at 3). All recover rho^-3/2 at z = 0. g = sqrt(1 - 2/r - Omega^2 rho^2)/(E - Omega L_z); a
//     spacelike flow aborts. The comoving path r^2 dphi/(g L) and the emission cosine use the same g; the face normal has no phi part, so
//     it stays orthogonal to the flow.
#include <cmath>
#include <vector>
#include <algorithm>
#include <iostream>
#include <iomanip>
#include <array>
#include <cstdlib>
#include <cstdint>
#include <fstream>
#include <string>
#include <stdexcept>
#include <cassert>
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
struct V {
 double x=0,y=0,z=0;
 V operator*(double a)const{return {x*a,y*a,z*a};}
 V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
};
// 08: regularised upper incomplete gamma Q(s, x) (series / continued fraction).
double gammaQ(double s,double x){
 if(x<=0)return 1;
 double gl=lgamma(s);
 if(x<s+1){double ap=s,sum=1/s,del=sum;for(int n=0;n<10000;n++){ap+=1;del*=x/ap;sum+=del;if(abs(del)<abs(sum)*1e-16)break;}
  return 1-sum*exp(-x+s*log(x)-gl);}
 double b=x+1-s,c=1/1e-300,d=1/b,h=d;
 for(int i=1;i<10000;i++){double an=-i*(i-s);b+=2;d=an*d+b;if(abs(d)<1e-300)d=1e-300;c=b+an/c;if(abs(c)<1e-300)c=1e-300;d=1/d;double del=d*c;h*=del;if(abs(del-1)<1e-16)break;}
 return exp(-x+s*log(x)-gl)*h;
}
struct Profile{
 double p=2;       // exponent
 double cut=9;     // s = h/H cutoff
 bool gauss=true;
 vector<double> lq; double du=0,umax=0;   // log Q(1/p, u^p) on u = h/a
 double kfac(double aH)const{return p*aH/tgamma(1/p);}   // n per unit s: tau0 * kfac(H/a) * exp(-(h/a)^p)
 double logq(double u)const{
  if(u<=0)return 0;
  double f=u/du;int k=int(f);if(k>=int(lq.size())-1)return lq.back();f-=k;return lq[k]+f*(lq[k+1]-lq[k]);
 }
};
struct Atmos{double H,es,face,ff,aH,h1;};   // 08: aH = a/H per row; h1 = Gaussian depth-one height (h variable)
static int lengthMode=0,rotMode=0;static double eta=0;
static double rin=6,rout=200,pad=1,srcIn=0,srcOut=0;static int iwall=0;   // 09; iwall=1 mirrors the black outer-wall rule at rin
static int vsplit=0,vmaxd=12;static double vdl=0.5,vdx=0.25;                 // 10
static int vblend=0,mapx=0;   // 13: mapx                                                          // 11
struct VTable{   // 10: tabulated vertical shapes (little-endian float64)
 int n=0,nx=0;double dx=0,cut=0;vector<double> r,lg,lk,kap;
 void load(const string& path){
  ifstream in(path,ios::binary);char magic[4];in.read(magic,4);
  if(!in||string(magic,4)!="VPRF")throw runtime_error("vprof magic");
  int32_t a[2];in.read((char*)a,8);n=a[0];nx=a[1];double h[2];in.read((char*)h,16);dx=h[0];cut=h[1];
  r.resize(n);in.read((char*)r.data(),8*n);
  for(auto* v:{&lg,&lk,&kap}){v->resize(size_t(n)*nx);in.read((char*)v->data(),8*size_t(n)*nx);}
  if(!in)throw runtime_error("vprof truncated");
 }
 // shapes of row j at x (log-linear in x between nodes; zero beyond the table)
 inline void row(int j,double x,double& g,double& k,double& kp)const{
  double f=x/dx;int i=int(f);if(i<0){i=0;f=0;}
  if(i>=nx-1){g=0;k=0;kp=0;return;}
  f-=i;size_t o=size_t(j)*nx+i;
  g=exp(lg[o]+f*(lg[o+1]-lg[o]));k=exp(lk[o]+f*(lk[o+1]-lk[o]));kp=kap[o]+f*(kap[o+1]-kap[o]);
 }
};
static VTable vtab;static bool useV=false;   // 10
static const double EDGES[]={6,6.0003,6.001,6.003,6.01,6.03,6.05,6.1,6.15,6.2,6.25,6.3,6.4,6.5,6.75,7,7.5,8,8.5,9,10,11,12,13.5,15,17,20,23,27,32,40,50,65,80,
                             100,120,140,160,170,180,185,190,193,195,197,198,199,199.5,199.8,200};   // 09: radial bins
constexpr int NB=int(sizeof(EDGES)/sizeof(EDGES[0]))-1;
inline int binOf(double x){int k=int(upper_bound(EDGES,EDGES+NB+1,x)-EDGES)-1;return clamp(k,0,NB-1);}
inline void spread(double* bins,double a,double b,double v){   // 09: v spread uniformly over [a, b] in rho, split at bin edges
 if(v==0)return;if(a>b)swap(a,b);int i=binOf(a),j=binOf(b);
 if(i==j||b-a<1e-13*a){bins[i]+=v;return;}
 double tot=0;for(int k=i;k<=j;k++){double lo=max(a,k==i?a:EDGES[k]),hi=min(b,k==j?b:EDGES[k+1]);if(hi>lo){bins[k]+=v*(hi-lo)/(b-a);tot+=(hi-lo);}}
}
inline bool dark(double rho){return (srcIn>0&&rho<rin+srcIn)||(srcOut>0&&rho>rout-srcOut);}   // 09: source mask

// 08: proper vertical length on the Schwarzschild slice at fixed rho: dl/dz = sqrt(rho^2/r^2 + (z/r)^2/(1 - 2/r)), r^2 = rho^2 + z^2.
inline double dldz(double rho,double z){double r2=rho*rho+z*z,r=sqrt(r2);return sqrt((rho*rho+z*z/(1-2/r))/r2);}
inline double properLength(double rho,double z){
 static const double x[4]={-0.861136311594053,-0.339981043584856,0.339981043584856,0.861136311594053},w[4]={0.347854845137454,0.652145154862546,0.652145154862546,0.347854845137454};
 double s=0;for(int i=0;i<4;i++)s+=w[i]*dldz(rho,.5*z*(x[i]+1));return .5*z*s;
}
inline double coordOfLength(double rho,double l){double z=l;for(int i=0;i<30;i++){double f=properLength(rho,z)-l;z-=f/dldz(rho,z);if(abs(f)<1e-15*max(1.,l))break;}return z;}
struct Model {
 vector<double> r;
 vector<Atmos> a;
 vector<V> table;
 vector<int> unmatched;
 double peak,t0,step;
 Profile prof;
 bool matched=false;
 double zfrac=.103;   // bound on z/r inside the support (angular search window)
 explicit Model(const char* path,double p,bool match,double eps){
  ifstream in(path);int n;
  if(!(in>>n>>peak)||n<2)throw runtime_error("model");
  for(int i=0;i<n;i++){
   double x; Atmos b; in>>x>>b.H>>b.es>>b.face>>b.ff;b.aH=sqrt(2.);b.h1=b.face;
   r.push_back(x);a.push_back(b);
  }
  in>>n>>t0>>step;table.resize(n);
  for(auto& b:table)in>>b.x>>b.y>>b.z;
  if(!in||r.front()>6.001||r.back()<200||r.back()<rout||r.front()>rin+1e-3)throw runtime_error("incomplete table");
  prof.p=p;prof.gauss=(p==2);matched=match;
  double maxHr=0,maxt=0;for(size_t i=0;i<r.size();i++){maxHr=max(maxHr,a[i].H/r[i]);maxt=max(maxt,a[i].es);}
  // the Gaussian face (model.dat) is a coordinate height; in proper-length mode the depth-one height is the same value of l
  if(!prof.gauss||match){
   double s=1/p,aRMS=sqrt(tgamma(s)/tgamma(3*s));
   // table of log Q on u = h/a, to where the omitted depth is below eps for the deepest column
   double u=0;prof.du=2e-4;while(maxt*gammaQ(s,pow(u,p))>eps*1e-3)u+=0.01;prof.umax=u+1;
   for(double v=0;v<=prof.umax;v+=prof.du)prof.lq.push_back(log(max(1e-300,gammaQ(s,pow(v,p)))));
   double ucut=0;while(maxt*gammaQ(s,pow(ucut,p))>eps)ucut+=1e-3;
   double maxaH=aRMS;
   for(size_t i=0;i<r.size();i++){
    auto&b=a[i];b.aH=aRMS;
    if(b.es>=1){
     // depth one: Q(1/p, u1^p) = 1/tau0, u1 = h1/a
     double lo=0,hi=prof.umax;for(int k=0;k<200;k++){double m=.5*(lo+hi);if(b.es*gammaQ(s,pow(m,p))>1)lo=m;else hi=m;}
     double u1=.5*(lo+hi);
     if(match&&b.h1>0)b.aH=b.h1/(u1*b.H);   // depth one placed at the Gaussian height; the face stays there
     else{if(match)unmatched.push_back(int(i));b.face=u1*b.aH*b.H;}
    }else{b.face=0;if(match)unmatched.push_back(int(i));}
    maxaH=max(maxaH,b.aH);
   }
   prof.cut=ucut*maxaH;   // in s = h/H, for the widest row
  }
  if(lengthMode==1)for(size_t i=0;i<r.size();i++)if(a[i].face>0)a[i].face=coordOfLength(r[i],a[i].face);
  if(useV){   // 10
   if(!prof.gauss||match)throw runtime_error("vprof needs p = 2, unmatched");
   if(vtab.n!=int(r.size()))throw runtime_error("vprof rows");
   for(size_t i=0;i<r.size();i++)if(abs(vtab.r[i]-r[i])>1e-9*r[i])throw runtime_error("vprof radii");
   prof.cut=vtab.cut;if(vtab.cut!=9)zfrac=min(0.305,prof.cut*maxHr*1.0001);
  }
  if(!prof.gauss||match)zfrac=min(0.305,prof.cut*maxHr*1.0001);
  if(prof.cut*maxHr>0.305)throw runtime_error("cutoff beyond the phase grid");
  zfrac*=pad;if(zfrac>0.305)throw runtime_error("padded window beyond the phase grid");   // 09
 }
 // 10: tabulated shapes at cylindrical radius x and z/H = s, blended between the bracketing rows
 void vshape(double x,int j,double s,double& g,double& k,double& kp)const{
  double f=(x-r[j])/(r[j+1]-r[j]);double g0,k0,p0,g1,k1,p1;
  if(vblend==2&&a[j].face>0&&a[j+1].face>0){   // 12: anchored monotone map (midplane and face), mapping derivative in k
   double H=a[j].H+f*(a[j+1].H-a[j].H),fc=a[j].face+f*(a[j+1].face-a[j].face),es=a[j].es+f*(a[j+1].es-a[j].es);
   double F=fc/H,gg[2],kk2[2],pp[2];
   for(int q=0;q<2;q++){
    double fq=a[j+q].face/a[j+q].H,sq,dq;
    if(s<F){double u=s/F;
     if(fq>=F/3){sq=s+(fq-F)*u*u*(3-2*u);dq=1+(fq-F)*6*u*(1-u)/F;}else{sq=s*fq/F;dq=fq/F;}}
    else{sq=s-F+fq;dq=1;}
    vtab.row(j+q,sq,gg[q],kk2[q],pp[q]);kk2[q]*=dq;
   }
   g=((1-f)*a[j].es*gg[0]+f*a[j+1].es*gg[1])/es;k=((1-f)*a[j].es*kk2[0]+f*a[j+1].es*kk2[1])/es;kp=pp[0]+f*(pp[1]-pp[0]);
   return;
  }
  if(vblend==1&&a[j].face>0&&a[j+1].face>0){   // 11: aligned at each row's depth-one height; blend tau0 g and tau0 k
   double H=a[j].H+f*(a[j+1].H-a[j].H),fc=a[j].face+f*(a[j+1].face-a[j].face),es=a[j].es+f*(a[j+1].es-a[j].es);
   double off=fc/H;
   vtab.row(j,max(0.,s-off+a[j].face/a[j].H),g0,k0,p0);vtab.row(j+1,max(0.,s-off+a[j+1].face/a[j+1].H),g1,k1,p1);
   g=((1-f)*a[j].es*g0+f*a[j+1].es*g1)/es;k=((1-f)*a[j].es*k0+f*a[j+1].es*k1)/es;kp=p0+f*(p1-p0);
   return;
  }
  vtab.row(j,s,g0,k0,p0);vtab.row(j+1,s,g1,k1,p1);
  g=g0+f*(g1-g0);k=k0+f*(k1-k0);kp=p0+f*(p1-p0);
 }
 Atmos at(double x,int &j) const{
  if(x<r[0]){j=0;return {0,0,0,0,0,0};}
  if(j<0||x<r[j]||x>r[j+1])j=int(upper_bound(r.begin(),r.end(),x)-r.begin())-1;
  auto l=a[j],h=a[j+1];double f=(x-r[j])/(r[j+1]-r[j]);
  return {l.H+f*(h.H-l.H),l.es+f*(h.es-l.es),l.face+f*(h.face-l.face),l.ff+f*(h.ff-l.ff),l.aH+f*(h.aH-l.aH),l.h1+f*(h.h1-l.h1)};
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
static double slopeD=2.06, normD=1+2.06*2/3;
static int ffmode=0;
struct Beam{
 V plane,es,vol,hyb;
 V pA,pB,eA,eB,vA,vB;
 double cp=0,ce=0,depth=0,moment=0,muz=0,height=0,occ=0,wall=0;
 double mue=-1,rhop=0,rhoe=0,dark=0;
 // 08: diagnostics
 double vbefore=0;             // V (Y, direct slope) emitted before the surface hit (the hit segment split linearly at the root)
 double hitFrac=-1;
 double hitPhase=-1;           // 10: phase of the depth-one hit (split segments)
 double minS=1e9,maxTau=0,minDist=1e9;   // over supported nodes: min h/H, max tau_v, min (|z| - face)/H (refined)
 double rhoW=0,win[3]={0,0,0};  // light-weighted rho; V by crossing window 1, 2, 3+
 double entIn=0,entOut=0,exIn=0,exOut=0,thinRow=0,missed=0,term=0,capped=0,shearW=0;
 // 09: radial bins (attenuated V, CIE Y; and the part emitted before the E hit), ordered crossings of the whole orbit
 double binT[NB]={},binB[NB]={};
 double xg[2]={0,0},xs[2]={0,0},xm[2]={0,0},xz[2]={-1,-1},xdir[2]={0,0},xord[2]={-1,-1},xfg[2]={-1,-1},xtau[2]={-1,-1},nmid=0,fgmid=-1;
 double cover()const{return 1-exp(-depth);}
};
struct Location{double phase,u,w,c,st,inv;};
struct Layer{double k=0,tau=0,z=0,rho=0,g=1,om=0,kap=1;};   // 08: kap = -d2(log k)/ds2 (1 for the Gaussian)
struct Ray{
 const Model& m;
 const vector<Orbit>& path;
 double h,E,L,Lz,np,root,amp;
 bool rgb;
 bool diag;
 int slot=-1;
 bool bins=false;                       // 09
 vector<pair<double,double>> dtrace;    // 09: (phase, line-of-sight depth) after each integration segment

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
 // 08: angular velocity about the disk axis at cylindrical radius rho, height z, spherical radius 1/u
 double omega(double rho,double z,double u){
  double o=1/(rho*sqrt(rho));
  if(rotMode==0)return o;
  if(rotMode==1)return u*sqrt(u);
  if(rotMode==2)return o*(1-2*u)/(1-2/rho);
  auto a=m.at(rho,slot);double hv=lengthMode?properLength(rho,z):z;double q=a.h1>0?min(3.,hv/a.h1):0;
  return o*(1+eta*q*q);
 }
 double g(const Location&a,double rho){
  if(rotMode==0)return sqrt(1-2*a.u-1/rho)/(E-Lz/(rho*sqrt(rho)));   // /07 arithmetic
  double z=abs(a.c)/a.u,o=omega(rho,z,a.u),q=1-2*a.u-o*o*rho*rho;
  if(q<=0)throw runtime_error("spacelike flow");
  return sqrt(q)/(E-Lz*o);
 }
 double mu(const Location&a,double slope,int sign){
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
  if(distance(l)<=0&&radial){b.ce=1;b.dark=1;b.rhoe=1/l.inv;b.vbefore=b.vol.y;return;}
  double l0=l.phase,r0=r.phase;
  if(distance(r)>0){
   if(diag){   // 08: look for a dip below the face between the nodes (a missed root)
    for(int j=1;j<16;j++){auto q=at(l.phase+(r.phase-l.phase)*j/16.);double rho=1/q.inv;if(rho<m.r[0]||rho>200)continue;
     auto A=m.at(rho,slot);if(A.H>0)b.minDist=min(b.minDist,distance(q)/A.H);if(distance(q)<=0&&A.face>0)b.missed=1;}
   }
   return;
  }
  for(int j=0;j<32;j++){auto a=at(.5*(l.phase+r.phase));if(distance(a)>0)l=a;else r=a;}
  double rho=1/r.inv;m.at(rho,slot);
  double slope=(m.a[slot+1].face-m.a[slot].face)/(m.r[slot+1]-m.r[slot]);
  double d=mu(r,slope,(r.c>0?1:-1));
  if(d<0&&abs(r.c)<1e-12)d=-d;
  if(d < -1.e-6 || d>1.000001)throw runtime_error("face cosine");
  b.ce=1;
  V c=dark(rho)?V{}:m.color(rho,g(r,rho),rgb);   // 09: masked source: the surface occults but is unlit
  b.es=c*((1+slopeD*d)/normD);
  b.eA=c;b.eB=c*d;b.mue=d;b.rhoe=rho;b.vbefore=b.vol.y;
  b.hitFrac=(r.phase-l0)/max(1e-300,r0-l0);b.hitPhase=r.phase;   // 10
 }
 Layer layer(Location v,double factor){
  double rho=1/v.inv;
  auto a=m.at(rho,slot);
  if(a.H==0)return {};
  double zc=abs(v.c)/v.u;
  double hv=lengthMode?properLength(rho,zc):zc;
  double z=hv/a.H;   // s = h/H
  if(z>m.prof.cut)return {};
  double gf=g(v,rho);
  double k,t,kap=1;
  if(useV){   // 10: tabulated profile
   double g,kk,kp;m.vshape(rho,slot,z,g,kk,kp);
   k=a.es*kk;t=a.es*g;kap=kp;
  }else if(m.prof.gauss&&!m.matched){
   k=a.es*sqrt(2/pi)*exp(-.5*z*z);
   t=a.es*erfc(z/sqrt(2.0));
  }else{
   double u=z/a.aH;   // h/a
   k=a.es*m.prof.kfac(1/a.aH)*exp(-pow(u,m.prof.p));
   t=a.es*exp(m.prof.logq(u));
   double pp=m.prof.p;kap=pp*(pp-1)*pow(max(u,1e-3),pp-2)/(a.aH*a.aH);   // curvature of (s/aH)^p in s
  }
  if(factor){k+=factor*a.ff*2/sqrt(pi)*exp(-z*z);if(ffmode==0)t+=factor*a.ff*erfc(z);}
  return {k/(v.u*v.u*L*gf*a.H),t,z,rho,gf,rotMode?omega(rho,zc,v.u)*rho*sqrt(rho)-1:0,kap};
 }
 // 10: recursive midpoint split of a segment (vsplit); the before-hit bins get each piece's own share of the hit segment
 void segment(Beam& b,Location lo,Location hi,const Layer& A,const Layer& B,int window,int d,double factor){
  bool split=false;
  if(d<vmaxd&&A.k>0&&B.k>0){
   if(abs(log(B.k/A.k))>vdl)split=true;
   double kp=max(A.kap,B.kap);if(kp>0&&abs(A.z-B.z)*sqrt(kp)>vdx)split=true;
  }
  if(!split){
   double hf=-2;
   if(b.ce&&b.hitPhase>=0)hf=b.hitPhase<=lo.phase?0.:(b.hitPhase>=hi.phase?1.:(b.hitPhase-lo.phase)/max(1e-300,hi.phase-lo.phase));
   advance(b,A,B,hi.phase-lo.phase,window,hf);return;
  }
  auto mloc=at(.5*(lo.phase+hi.phase));Layer M=layer(mloc,factor);
  segment(b,lo,mloc,A,M,window,d+1,factor);segment(b,mloc,hi,M,B,window,d+1,factor);
 }
 void advance(Beam& b,Layer l,Layer r,double width,int window,double hf=-2){
  if(l.k+r.k==0)return;
  double dt=width*.5*(l.k+r.k);
  if(l.k>0&&r.k>0&&abs(l.k-r.k)>1.e-5*(l.k+r.k))
   {
   dt=width*(r.k-l.k)/log(r.k/l.k);
   // 08: the chord correction uses the profile's own curvature (exactly the /06 factor for the Gaussian, kap = 1)
   if( abs(l.z-r.z)<.5)dt*=1+pow(l.z-r.z,2)*(l.kap==1&&r.kap==1?1.:.5*(l.kap+r.kap))/12;
  }
  double q=exp(-b.depth);
  b.depth+=dt;
  if(dt<1.e-13)return;
  double w=-expm1(-dt);
  double v=dt<1.e-4?dt*(.5-dt*(1./3-dt*.125)):w/dt-exp(-dt);
  double wl=q*(w-v),wr=q*v;
  double yl=0,yr=0;   // 09
  auto add=[&](const Layer& a,double weight,double& y){
   if(a.k==0||weight<1.e-14)return;
   if(dark(a.rho))return;   // 09: masked source (the depth above is kept)
   V c=m.color(a.rho,a.g,rgb);
   V value=c*(weight*(1+slopeD*a.tau)/normD);
   b.vol=b.vol+value;
   b.vA=b.vA+c*weight;b.vB=b.vB+c*(weight*a.tau);
   b.height+=a.z*value.y;b.moment+=a.tau*value.y;
   b.rhoW+=a.rho*value.y;b.win[min(window,2)]+=value.y;b.shearW+=abs(a.om)*value.y;   // 08
   y=value.y;
  };
  add(l,wl,yl);add(r,wr,yr);
  if(bins&&yl+yr>0){   // 09: split at bin edges, uniformly in rho over the segment; the hit segment split at the root
   double v=yl+yr;spread(b.binT,l.rho,r.rho,v);
   if(!b.ce)spread(b.binB,l.rho,r.rho,v);
   else if(hf>-2){if(hf>0)spread(b.binB,l.rho,l.rho+hf*(r.rho-l.rho),hf*v);}   // 10: split piece
   else if(b.hitFrac>=0&&b.hitFrac>0)spread(b.binB,l.rho,l.rho+b.hitFrac*(r.rho-l.rho),b.hitFrac*v);
  }
 }
 Beam integrate(const vector<double>& grid,double factor){
  Beam b;
  double end=(path.size()-1)*h;
  int window=-1;
  for(double mid=root;mid-.31<end;mid+=pi){
   if(!b.cp&&mid<=end){
    auto a=at(mid);
    if(a.u>=1./200&&a.u<=1./6){
     double rho=1/a.u, d=abs(mu(a,0,1));
     b.cp=1;b.muz=d;b.rhop=rho;
     V c=m.color(rho,g(a,rho),rgb);
     b.plane=c*((1+slopeD*d)/normD);
     b.pA=c;b.pB=c*d;
    }
   }
   if(b.ce&&b.depth>22){if(b.cp)break;else continue;}
   double span=asin(min(1.,m.zfrac/amp));
   if(mid-span>=end)continue;
   int start=lower_bound(grid.begin(),grid.end(),max(-span,-mid))-grid.begin();
   start=max(0,start-1);
   auto prev=at(max(0.,mid+grid[start]));
   bool cached=false,counted=false;Layer last;
   for(int i=start+1;i<int(grid.size())&&prev.phase<end&&prev.phase<mid+span;i++){
    if(b.ce&&b.depth>22){b.capped=1;break;}
    auto next=at(min(end,mid+grid[i]));
    auto l=prev,r=next;prev=next;
    const double minv=1./rout,maxv=1./rin;   // 09: the E and V support (default 6..200)
    if(max(l.inv,r.inv)<minv||min(l.inv,r.inv)>maxv){cached=false;continue;}
    if(!counted){counted=true;window++;}
    bool fromOuter=l.inv<minv, fromInner=l.inv>maxv;
    if(fromOuter||fromInner)l=boundary(l,r,fromOuter?minv:maxv);
    if(r.inv<minv||r.inv>maxv){if(r.inv>maxv)b.exIn=1;else b.exOut=1;r=boundary(l,r,r.inv<minv?minv:maxv);}
    if(fromInner)b.entIn=1;if(fromOuter)b.entOut=1;
    if(!b.ce)surface(b,l,r,fromOuter||fromInner);
    if(b.depth>22)continue;
    Layer left=(cached&&!fromInner&&!fromOuter)?last:layer(l,factor);
    if((fromOuter||(iwall&&fromInner))&&left.tau>=1){b.wall=exp(-b.depth);b.depth=40;if(diag)dtrace.push_back({l.phase,b.depth});continue;}
    last=layer(r,factor);cached=true;
    if(diag){
     double rho=1/r.inv;auto A=m.at(rho,slot);
     if(A.H>0){double zc=abs(r.c)/r.u,hv=lengthMode?properLength(rho,zc):zc;b.minS=min(b.minS,hv/A.H);
      b.minDist=min(b.minDist,(zc-A.face)/A.H);if(A.es<1)b.thinRow=1;}
     b.maxTau=max(b.maxTau,max(left.tau,last.tau));
    }
    if(useV&&vsplit)segment(b,l,r,left,last,window,0,factor);else advance(b,left,last,r.phase-l.phase,window);   // 10
    if(diag)dtrace.push_back({r.phase,b.depth});   // 09
    if(b.hitFrac>=0){b.vbefore+=b.hitFrac*(b.vol.y-b.vbefore);b.hitFrac=-2;}
   }
  }
  b.occ=b.cover();
  // hybrid: the surface on rays that hit it, the volume elsewhere
  b.hyb=b.ce?b.es:b.vol;
  if(diag)crossings(b);
  return b;
 }
 // 09: transmission exp(-depth) accumulated before phase ph (the depth trace is ordered in phase)
 double fgAt(double ph)const{
  double d=0;for(auto&q:dtrace){if(q.first>ph)break;d=q.second;}return exp(-d);
 }
 double tauv(double rho,double z){
  auto a=m.at(max(rho,m.r[0]),slot);if(a.H<=0)return 0;
  double s=z/a.H;if(s>m.prof.cut)return 0;
  if(m.prof.gauss&&!m.matched)return a.es*erfc(s/sqrt(2.0));
  return a.es*exp(m.prof.logq(s/a.aH));
 }
 // 09: ordered crossings of the cylinders rho = rin, rout and of the midplane over the whole orbit, on the orbit nodes (spacing h),
 //     each cylinder crossing refined by bisection in 1/rho
 void crossings(Beam&b){
  double end=(path.size()-1)*h;
  auto rinv=[&](int k){double ph=k*h,u=path[k].u;double c=nz*cos(ph)+np*sin(ph);double st=sqrt(max(1.e-28,1-c*c));return u/st;};
  vector<double> roots;for(double mid=root;mid<=end;mid+=pi)if(mid>=0)roots.push_back(mid);
  for(double ph:roots){auto a=at(ph);double rho=1/a.u;if(a.u>0&&rho>=rin&&rho<=rout){if(b.nmid==0)b.fgmid=fgAt(ph);b.nmid++;}}
  const double edge[2]={rin,rout};
  double prev=rinv(0);
  for(int k=1;k<int(path.size());k++){
   double cur=rinv(k);
   for(int e=0;e<2;e++){
    double t=1/edge[e];
    if((prev-t)*(cur-t)<0){
     auto l=at((k-1)*h),r=at(min(end,k*h));
     auto x=boundary(l,r,t);
     double z=abs(x.c)/x.u,zr=abs(x.c);
     b.xg[e]++;
     auto A=m.at(max(edge[e],m.r[0]),slot);
     bool slab=zr<=0.103,gas=A.H>0&&z/A.H<m.prof.cut;
     if(gas)b.xm[e]++;
     if(slab){
      if(b.xs[e]==0){
       b.xz[e]=z;b.xdir[e]=cur<prev?1:-1;b.xfg[e]=fgAt(x.phase);b.xtau[e]=tauv(edge[e],z);
       b.xord[e]=double(lower_bound(roots.begin(),roots.end(),x.phase)-roots.begin());
      }
      b.xs[e]++;
     }
    }
   }
   prev=cur;
  }
 }
};
inline double unit(uint64_t x){
 x+=0x9E3779B97F4A7C15ull;x=(x^(x>>30))*0xBF58476D1CE4E5B9ull;x=(x^(x>>27))*0x94D049BB133111EBull;x^=x>>31;
 return (x>>11)*(1.0/9007199254740992.0);
}
inline double sum(const double* a){double s=0;for(int k=0;k<NB;k++)s+=a[k];return s;}
constexpr int FIELDS=64;   // 09: 44 /08 fields + 20 crossing fields
// i j weight alpha psi | pA pB eA eB vA vB | plane es volume | cp ce occ | muz mue rhop rhoe | height wall dark |
// 08: vbefore minS maxTau minDist rhoW win1 win2 win3 entIn entOut thinRow missed term capped shearW depth moment hyb exIn exOut
// 09: xgIn xsIn xmIn xzIn xdirIn xordIn xfgIn xtauIn xgOut xsOut xmOut xzOut xdirOut xordOut xfgOut xtauOut nmid fgmid binsum binBsum
int main(int argc,char**argv){
 if(argc<17){cerr<<"model.dat rays|map|probe N steps_per_pi log_step ff_factor ffmode slopeD offset p matched eps lengthMode rotMode eta diag [rin= rout= pad= srcin= srcout= iwall= bins= vprof= vsplit= vdl= vdx= vmaxd= vblend= mapx=] (then R, or R alpha psi, from stdin)\n";return 2;}
 string binPath;
 for(int i=17;i<argc;i++){   // 09: key=value options
   string a=argv[i];auto q=a.find('=');if(q==string::npos)return 3;string k=a.substr(0,q),v=a.substr(q+1);
   if(k=="rin")rin=stod(v);else if(k=="rout")rout=stod(v);else if(k=="pad")pad=stod(v);else if(k=="srcin")srcIn=stod(v);else if(k=="srcout")srcOut=stod(v);
   else if(k=="iwall")iwall=stoi(v);else if(k=="bins")binPath=v;
   else if(k=="vprof"){vtab.load(v);useV=true;}else if(k=="vsplit")vsplit=stoi(v);else if(k=="vdl")vdl=stod(v);else if(k=="vdx")vdx=stod(v);   // 10
   else if(k=="vblend")vblend=stoi(v);   // 11
   else if(k=="mapx")mapx=stoi(v);   // 13
   else if(k=="vmaxd")vmaxd=stoi(v);else return 3;
 }
 if(rin<6||rout>200||rin>=rout||pad<1||srcIn<0||srcOut<0)return 3;
 string mode=argv[2];bool map=mode=="map",probe=mode=="probe";
 if(!map&&!probe&&mode!="rays")return 4;
 int N=stoi(argv[3]),B=stoi(argv[4]);double ds=stod(argv[5]),ff=stod(argv[6]),h=pi/B;
 ffmode=stoi(argv[7]);slopeD=stod(argv[8]);normD=1+2*slopeD/3;double off=stod(argv[9]);
 double p=stod(argv[10]);bool matched=stoi(argv[11])!=0;double eps=stod(argv[12]);lengthMode=stoi(argv[13]);rotMode=stoi(argv[14]);eta=stod(argv[15]);
 bool diag=stoi(argv[16])!=0;
 if(N<4||N%4||B<16||ds<=0||ds>.2||ff<0||(ffmode!=0&&ffmode!=1)||slopeD<0||off>=1||p<1||p>4||eps<=0||lengthMode<0||lengthMode>1||rotMode<0||rotMode>3)return 3;
 Model m(argv[1],p,matched,eps);
 cerr<<"profile p="<<p<<" matched="<<matched<<" cut s="<<m.prof.cut<<" zfrac="<<m.zfrac<<" unmatched rows="<<m.unmatched.size()<<" length="<<lengthMode<<" rot="<<rotMode<<" eta="<<eta
      <<" rows="<<m.r.size()<<" rin="<<rin<<" rout="<<rout<<" pad="<<pad<<" srcin="<<srcIn<<" srcout="<<srcOut<<" iwall="<<iwall<<" vprof="<<(useV?vtab.n:0)<<" cut="<<(useV?vtab.cut:0.)<<" vsplit="<<vsplit<<" vblend="<<vblend<<" bins="<<NB<<"\n";
 ofstream binOut;if(!binPath.empty()){if(mode!="rays")return 3;binOut.open(binPath,ios::binary);if(!binOut)return 3;}
 uint64_t seed=off<0?uint64_t(-off):0;
 vector<double> grid;
 for(int i=1;grid.empty()||grid.back()<.31;i++)grid.push_back(.00006*sinh(i*ds));
 vector<double> full;for(auto it=grid.rbegin();it!=grid.rend();++it)full.push_back(-*it);
 full.push_back(0);full.insert(full.end(),grid.begin(),grid.end());
 double R;
 if(probe)cout<<setprecision(17)<<"R,alpha,psi,pA,pB,eA,eB,vA,vB,plane,es,volume,cp,ce,occ,muz,mue,rhop,rhoe,height,wall,dark,vbefore,minS,maxTau,minDist,rhoW,win1,win2,win3,entIn,entOut,thinRow,missed,term,capped,shearW,depth,moment,hyb,exIn,exOut,"
                 "xgIn,xsIn,xmIn,xzIn,xdirIn,xordIn,xfgIn,xtauIn,xgOut,xsOut,xmOut,xzOut,xdirOut,xordOut,xfgOut,xtauOut,nmid,fgmid,binsum,binBsum\n";
 while(cin>>R){
  double v=sqrt(2/R),stat=(3-R)*sqrt((R+6)/(R*R*R)),sq=27/(R*R);
  double crit=acos(clamp((stat-sq*v)/(1+sq*v*v),-1.,1.));
  double pa=0,pp=0;
  if(probe)cin>>pa>>pp;
  int rows=probe?1:(map?N*N/8:N);
  int cols=probe?1:(map?4:N);
  const int MAPF=mapx?22:16;   // 13
  vector<float> raster(map?size_t(N)*N/2*MAPF:0);
  vector<double> rec(mode=="rays"?size_t(rows)*cols*FIELDS:0);
  vector<float> brec(binOut.is_open()?size_t(rows)*cols*2*NB:0);   // 09
  vector<Beam> single(probe?1:0);
  vector<double> termOf(probe?1:0);
  string err;
  #pragma omp parallel for schedule(dynamic,8)
  for(int i=0;i<rows;i++){
   try{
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
   double term=3;   // 08: 0 escaped outward (u <= 0), 1 into the horizon, 2 beyond 230 moving out, 3 orbit length cap
   for(int j=1;j<=12*B;j++){
    auto q=rk(orbit.back(),h);orbit.push_back(q);
    if(q.u<=0){term=0;break;}if(q.u>=.5&&q.w>0){term=1;break;}if(q.u<1./230&&q.w<0){term=2;break;}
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
    Ray ray{m,orbit,h,E,L,L*(nx*sn-ny*cs),np,atan2(nz,-np),hypot(nz,np),map,diag&&!map};
    ray.bins=binOut.is_open()||probe;   // 09
    Beam b=ray.integrate(full,ff);
    b.term=term;
    if(probe){single[0]=b;continue;}
    if(map){
     float* dst=&raster[MAPF*pixel];
     for(auto val:{b.plane,b.es,b.vol,b.hyb}){*dst++=float(val.x);*dst++=float(val.y);*dst++=float(val.z);}
     *dst++=float(b.cp);*dst++=float(b.ce);*dst++=float(b.occ);*dst++=float(b.ce?b.ce:b.occ);
     if(mapx){*dst++=float(b.pA.y);*dst++=float(b.pB.y);*dst++=float(b.rhop);*dst++=float(b.eA.y);*dst++=float(b.eB.y);*dst++=float(b.rhoe);}   // 13
    }else{
     double* d=&rec[(size_t(i)*cols+j)*FIELDS];
     double q[FIELDS]={double(i),double(j),wt,alpha,psi,b.pA.y,b.pB.y,b.eA.y,b.eB.y,b.vA.y,b.vB.y,b.plane.y,b.es.y,b.vol.y,
                       b.cp,b.ce,b.occ,b.muz,b.mue,b.rhop,b.rhoe,b.height,b.wall,b.dark,
                       b.vbefore,b.minS,b.maxTau,b.minDist,b.rhoW,b.win[0],b.win[1],b.win[2],b.entIn,b.entOut,b.thinRow,b.missed,b.term,b.capped,b.shearW,b.depth,b.moment,b.hyb.y,b.exIn,b.exOut,
                       b.xg[0],b.xs[0],b.xm[0],b.xz[0],b.xdir[0],b.xord[0],b.xfg[0],b.xtau[0],b.xg[1],b.xs[1],b.xm[1],b.xz[1],b.xdir[1],b.xord[1],b.xfg[1],b.xtau[1],
                       b.nmid,b.fgmid,sum(b.binT),sum(b.binB)};
     copy(q,q+FIELDS,d);
     if(!brec.empty()){float* f=&brec[(size_t(i)*cols+j)*2*NB];for(int k=0;k<NB;k++){f[k]=float(b.binT[k]);f[NB+k]=float(b.binB[k]);}}
    }
   }
   }catch(const exception&e){
    #pragma omp critical
    err=e.what();
   }
  }
  if(!err.empty()){cerr<<"error: "<<err<<"\n";return 5;}
  if(probe){
   auto&b=single[0];
   cout<<R<<","<<pa<<","<<pp;
   for(double x:{b.pA.y,b.pB.y,b.eA.y,b.eB.y,b.vA.y,b.vB.y,b.plane.y,b.es.y,b.vol.y,b.cp,b.ce,b.occ,b.muz,b.mue,b.rhop,b.rhoe,b.height,b.wall,b.dark,
                 b.vbefore,b.minS,b.maxTau,b.minDist,b.rhoW,b.win[0],b.win[1],b.win[2],b.entIn,b.entOut,b.thinRow,b.missed,b.term,b.capped,b.shearW,b.depth,b.moment,b.hyb.y,b.exIn,b.exOut,
                 b.xg[0],b.xs[0],b.xm[0],b.xz[0],b.xdir[0],b.xord[0],b.xfg[0],b.xtau[0],b.xg[1],b.xs[1],b.xm[1],b.xz[1],b.xdir[1],b.xord[1],b.xfg[1],b.xtau[1],
                 b.nmid,b.fgmid,sum(b.binT),sum(b.binB)})
    cout<<","<<x;
   cout<<"\n";continue;
  }
  if(map){cout.write((const char*)raster.data(),sizeof(float)*raster.size());continue;}
  cout.write((const char*)rec.data(),sizeof(double)*rec.size());
  if(binOut.is_open())binOut.write((const char*)brec.data(),sizeof(float)*brec.size());
 }
}
