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
D dens(vector<int> types,D sec,unsigned seed,State*out=nullptr){ mt19937 g(seed); auto U=[&]{ return (g()%1000003)/1000003.; }; auto t0=chrono::steady_clock::now(); auto el=[&]{ return chrono::duration<D>(chrono::steady_clock::now()-t0).count(); };
 D area=0; for(int t:types) area+=P[t].area; D best=1e18; State top; int rounds=8; for(int r=0;r<rounds;r++){ State q; q.k=types.size(); D cur=1e18,H; D wide=0;
  for(int t=0;t<4000&&cur>1e17;t++){ int first[64]; memset(first,-1,sizeof first); for(int i=0;i<q.k;i++){ q.type[i]=types[i]; int b=first[types[i]]; if(b<0) first[types[i]]=q.a[i]=g()%NA; else q.a[i]=(b+180)%NA; }
    if(g()%2) for(int i=q.k-1;i>0;i--){ int j=g()%(i+1); swap(q.type[i],q.type[j]); swap(q.a[i],q.a[j]); }
    wide=0; for(int i=0;i<q.k;i++) wide+=P[q.type[i]].p[q.a[i]].w; q.T=wide*(.25+.9*U()); for(int i=0;i<q.k;i++) q.x[i]=U()*q.T; q.s=U()*q.T; cur=rate(q,H); }
  State b=q; D bb=cur,from=el(),len=(sec-from)/(rounds-r); while(true){ D part=(el()-from)/len; if(part>=1) break; for(int z=0;z<40;z++){ State o=q; D m=pow(10.,2.2*(1-part))*.9; int c=g()%10; int i=g()%q.k; auto N=[&]{ D v=(U()-.5)*2; return v*m; };
     if(c<4) o.x[i]+=N(); else if(c<6) o.s+=N(); else if(c<7) o.T=max(40.,o.T+N()); else if(c<9){ int d=1+int(g()%max(1,int(12*(1-part)))); if(g()%2) d=-d; int id=o.type[i]; if(g()%8==0) d=180; for(int j=0;j<q.k;j++) if(o.type[j]==id&&(g()%8||j==i)) o.a[j]=((o.a[j]+d)%NA+NA)%NA; } else if(q.k>2){ int j=g()%q.k; swap(o.type[i],o.type[j]); swap(o.a[i],o.a[j]); if(g()%2) swap(o.x[i],o.x[j]); }
     D v=rate(o,H); D temp=.03*area*pow(.02,part); if(v<cur||exp((cur-v)/temp)>U()) q=o,cur=v; if(v<bb) bb=v,b=o; } if(part>.6&&g()%50==0) q=b,cur=bb; }
  if(bb<best) best=bb,top=b; }
 if(out) *out=top; return area/best; }
int main(){ D sec; int k; cin>>sec>>k; P.resize(k); for(auto&p:P){ int m; cin>>m; p.v.resize(m); for(auto&q:p.v) cin>>q[0]>>q[1]; D a=0; for(int i=0;i<m;i++){ auto&u=p.v[i],&w=p.v[(i+1)%m]; a+=u[0]*w[1]-u[1]*w[0]; } p.area=abs(a)/2; for(int j=0;j<NA;j++) p.p.push_back(prof(p,j*pi/180)); }
 vector<D> d(k); for(int i=0;i<k;i++){ d[i]=dens({i,i},sec/2,1+i); printf("one %d area %.0f dens %.4f\n",i,P[i].area,d[i]); }
 for(int i=0;i<k;i++) for(int j=i+1;j<k;j++){ D m=dens({i,i,j,j},sec,100+i*17+j),m2=dens({i,j},sec/2,300+i*17+j); D A=2*P[i].area,B=2*P[j].area,e=(A+B)/(A/d[i]+B/d[j]); printf("pair %d %d apart %.4f mixed4 %.4f mixed2 %.4f gain %.4f\n",i,j,e,m,m2,max(m,m2)-e); } 
}
