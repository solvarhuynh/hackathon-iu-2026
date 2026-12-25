// Densest periodic cell of k given pieces (free angles) by annealing on vertical contact profiles.
// stdin: seconds, k types: m, then points. For every type alone {A,A'} and every pair {A,A',B,B'}.
#include <bits/stdc++.h>
using namespace std;
using D=double; const D pi=acos(-1.); D C=3; // column width
struct Prof{ vector<float> lo,hi; D w; };
struct Poly{ vector<array<D,2>> v; D area; vector<Prof> p; };
Prof prof(const Poly&q,D a){ D c=cos(a),s=sin(a); vector<array<D,2>> r; D x0=1e18,x1=-1e18; for(auto&p:q.v){ r.push_back({c*p[0]-s*p[1],s*p[0]+c*p[1]}); x0=min(x0,r.back()[0]); x1=max(x1,r.back()[0]); }
 int n=max(1,int(ceil((x1-x0)/C))); Prof f; f.w=x1-x0; f.lo.assign(n,1e9f); f.hi.assign(n,-1e9f);
 for(size_t i=0,m=r.size();i<m;i++){ auto a=r[i],b=r[(i+1)%m]; if(a[0]>b[0]) swap(a,b); a[0]-=x0,b[0]-=x0; int j0=min(n-1,int(a[0]/C)),j1=min(n-1,int(b[0]/C));
  for(int j=j0;j<=j1;j++){ D l=max(a[0],j*C),h=min(b[0],(j+1)*C); if(h<l) h=l; auto y=[&](D x){ return b[0]-a[0]<1e-9? a[1]:a[1]+(b[1]-a[1])*(x-a[0])/(b[0]-a[0]); }; D m=b[0]-a[0]<1e-9? 0:y((l+h)/2); D u,v; if(b[0]-a[0]<1e-9) u=min(a[1],b[1]),v=max(a[1],b[1]); else u=v=m; f.lo[j]=min(f.lo[j],float(u)); f.hi[j]=max(f.hi[j],float(v)); } }
 return f; }
const int NA=360; // 1 degree
vector<Poly> P;
struct State{ int k; int type[6]; int a[6]; D x[6]; D T,s; };
// smallest y(j)-y(i) with j above i, j shifted by dx columns, period n columns
float touch(const Prof&A,const Prof&B,int dx,int n){ float r=-1e9; int na=A.lo.size(),nb=B.lo.size(); dx%=n; if(dx<0) dx+=n; // B columns at dx+t*n
 for(int o=dx-((dx+nb)/n+1)*n;o<na;o+=n){ int f=max(0,o),t=min(na,o+nb); for(int c=f;c<t;c++) r=max(r,A.hi[c]-B.lo[c-o]); } return r; }
float selfx(const Prof&A,int n){ return touch(A,A,0,n); }
D rate(const State&q,D&H){ int n=max(1,int(lround(q.T/C))); const Prof*f[6]; int x[6]; D y[6]; for(int i=0;i<q.k;i++){ f[i]=&P[q.type[i]].p[q.a[i]]; if(int(f[i]->lo.size())>n+int(0.9*n)) return 1e18; x[i]=int(floor(q.x[i]/C)); 
  // overlap with own horizontal image
  int m=f[i]->lo.size(); if(m>n){ for(int c=n;c<m;c++){ // image at +n: intervals must be disjoint in column c
     float l1=f[i]->lo[c],h1=f[i]->hi[c],l2=f[i]->lo[c-n],h2=f[i]->hi[c-n]; if(l1<h2&&l2<h1) return 1e18; } } }
 y[0]=0; for(int i=1;i<q.k;i++){ y[i]=-1e9; for(int j=0;j<i;j++) y[i]=max(y[i],y[j]+(D)touch(*f[j],*f[i],x[i]-x[j],n)); if(y[i]<-1e8) return 1e18; }
 int s=int(floor(q.s/C)); H=0; for(int w=1;w<=5;w++) for(int i=0;i<q.k;i++) for(int j=0;j<q.k;j++){ D t=touch(*f[i],*f[j],x[j]+w*s-x[i],n); if(t>-1e8) H=max(H,(y[i]+t-y[j])/w); }
 D A=0,top=0; for(int i=0;i<q.k;i++){ A+=P[q.type[i]].area; top=max(top,y[i]+*max_element(f[i]->hi.begin(),f[i]->hi.end())); for(int j=0;j<q.k;j++) if(top-y[j]-*min_element(f[j]->lo.begin(),f[j]->lo.end())>5.5*H) return 1e18; } if(H*n*C<A*1.001) return 1e18; return H*n*C; }
D dens(vector<int> types,D sec,unsigned seed,State*out=nullptr,const State*init=nullptr){ mt19937 g(seed); auto U=[&]{ return (g()%1000003)/1000003.; }; auto t0=chrono::steady_clock::now(); auto el=[&]{ return chrono::duration<D>(chrono::steady_clock::now()-t0).count(); };
 D area=0; for(int t:types) area+=P[t].area; D best=1e18; State top; int rounds=init?6:8; for(int r=0;r<rounds;r++){ State q; q.k=types.size(); D cur=1e18,H; D wide=0; bool warm=init&&r%3!=2;
  if(warm){ // copies of the pair cell, the other pieces anywhere
   for(int t=0;t<300&&cur>1e17;t++){ q=*init; int reps=0; for(int x:types) reps+=x==init->type[0]; reps/=2; q.T=init->T; q.s=fmod(reps*init->s,q.T); q.k=types.size(); for(int c=1;c<reps;c++) for(int i=0;i<2;i++) q.type[2*c+i]=init->type[i],q.a[2*c+i]=init->a[i],q.x[2*c+i]=init->x[i]+c*init->s; for(int i=2*reps;i<q.k;i++) q.type[i]=types[i],q.a[i]=g()%NA,q.x[i]=U()*q.T; if(g()%2) for(int i=2*reps;i<q.k;i++){ int j=g()%(i+1); swap(q.type[i],q.type[j]); swap(q.a[i],q.a[j]); swap(q.x[i],q.x[j]); } cur=rate(q,H);} }
  else for(int t=0;t<4000&&cur>1e17;t++){ int first[64]; memset(first,-1,sizeof first); for(int i=0;i<q.k;i++){ q.type[i]=types[i]; int b=first[types[i]]; if(b<0) first[types[i]]=q.a[i]=g()%NA; else q.a[i]=(b+180)%NA; }
    if(g()%2) for(int i=q.k-1;i>0;i--){ int j=g()%(i+1); swap(q.type[i],q.type[j]); swap(q.a[i],q.a[j]); }
    wide=0; for(int i=0;i<q.k;i++) wide+=P[q.type[i]].p[q.a[i]].w; q.T=wide*(.25+.9*U()); for(int i=0;i<q.k;i++) q.x[i]=U()*q.T; q.s=U()*q.T; cur=rate(q,H); }
  if(cur>1e17) continue;
  State b=q; D bb=cur,from=el(),len=(sec-from)/(rounds-r); const D hot=warm?(r%3?.3:.6):1; while(true){ D part=(el()-from)/len; if(part>=1) break; for(int z=0;z<40;z++){ State o=q; D m=pow(10.,2.2*hot*(1-part))*.9; int c=g()%10; int i=g()%q.k; auto N=[&]{ D v=(U()-.5)*2; return v*m; };
     if(c<4) o.x[i]+=N(); else if(c<6) o.s+=N(); else if(c<7) o.T=max(40.,o.T+N()); else if(c<9){ int d=1+int(g()%max(1,int(12*hot*(1-part)))); if(g()%2) d=-d; int id=o.type[i]; if(g()%8==0) d=180; int how=g()%8; for(int j=0;j<q.k;j++) if(o.type[j]==id&&(how>1||j==i)) o.a[j]=((o.a[j]+d)%NA+NA)%NA; } else if(q.k>2){ int j=g()%q.k; if(g()%2){ swap(o.type[i],o.type[j]); swap(o.a[i],o.a[j]); if(g()%2) swap(o.x[i],o.x[j]); } else if(P[o.type[i]].area<.4*P[types[0]].area) o.x[i]=U()*o.T,o.a[i]=g()%NA; }
     D v=rate(o,H); D temp=.03*hot*area*pow(.02,part); if(v<cur||exp((cur-v)/temp)>U()) q=o,cur=v; if(v<bb) bb=v,b=o; } if(part>.6&&g()%50==0) q=b,cur=bb; }
  if(bb<best) best=bb,top=b; }
 if(out) *out=top; return area/best; }
int main(){ D sec; int k; cin>>sec>>k; P.resize(k); for(auto&p:P){ int m; cin>>m; p.v.resize(m); for(auto&q:p.v) cin>>q[0]>>q[1]; D a=0; for(int i=0;i<m;i++){ auto&u=p.v[i],&w=p.v[(i+1)%m]; a+=u[0]*w[1]-u[1]*w[0]; } p.area=abs(a)/2; for(int j=0;j<NA;j++) p.p.push_back(prof(p,j*pi/180)); }
 vector<State> top(k); auto say=[&](vector<int> t,D d){ D a=0; for(int x:t) a+=P[x].area; printf("cell %.6f %.1f",d,a); for(int x:t) printf(" %d",x); puts(""); fflush(stdout); };
 for(int i=0;i<k;i++) say({i,i},dens({i,i},sec*(i<5?1.5:.7),1+i,&top[i]));
 D big=P[0].area; for(int i=0;i<k;i++) big=max(big,P[i].area);
 for(int i=0;i<min(k,5);i++) say({i,i,i,i},dens({i,i,i,i},2*sec,50+i,nullptr,&top[i]));
 for(int i=0;i<min(k,5);i++) for(int j=0;j<k;j++) if(P[j].area<.4*P[i].area){ say({i,i,j},dens({i,i,j},sec,100+i*17+j,nullptr,&top[i])); say({i,i,j,j},dens({i,i,j,j},sec,400+i*17+j,nullptr,&top[i])); } }
