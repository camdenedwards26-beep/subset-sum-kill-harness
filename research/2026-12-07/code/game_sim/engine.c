// Subset-sum "puzzle" engine: exact backtracking players with pluggable strategy genes.
// Every player is COMPLETE (exact): it returns 1 (YES, with witness) or 0 (NO) or -1 (node cap hit).
// Work is measured in search nodes, a machine-independent count.
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

typedef long long ll;

typedef struct {
    int order;      // 0 desc, 1 asc, 2 given order, 3 dynamic closest-fit, 4 dynamic largest-fitting
    int branch;     // 0 include-first, 1 exclude-first, 2 adaptive (include if a <= need*ratio)
    double ratio;   // used by branch==2
    int memo;       // 1: memoize failed (depth,need) states in a hash table (DP-like player)
    int modprune;   // 0 none, else modulus m: prune if need mod m unreachable by remaining items' subset sums mod m
    int lookahead;  // 1: if need equals some single remaining item -> immediate yes; check need==suffix total
} Strat;

static int n_g; static ll *a_g; static ll *suf_g; static ll nodes_g, cap_g; static Strat S_g;
static int *pick_g; static int *used_g;
// modprune tables: reach[i][r] = can subset of items i..n-1 hit residue r mod m
static unsigned char *reach_g; static int m_g;
static double W_g[6];
void set_weights(const double*w){ for(int i=0;i<6;i++) W_g[i]=w[i]; }

// memo hash of failed states (depth, need)
static ll *hk_need; static int *hk_dep; static size_t hsize, hcount;
static uint64_t hh(ll need, int d){ uint64_t x=(uint64_t)need*0x9E3779B97F4A7C15ULL ^ (uint64_t)d*0xBF58476D1CE4E5B9ULL; x^=x>>31; return x; }
static int hfind(ll need,int d){ size_t i=hh(need,d)&(hsize-1); while(hk_dep[i]>=0){ if(hk_dep[i]==d&&hk_need[i]==need) return 1; i=(i+1)&(hsize-1);} return 0; }
static void hins(ll need,int d){ if(hcount*2>hsize) return; size_t i=hh(need,d)&(hsize-1); while(hk_dep[i]>=0) i=(i+1)&(hsize-1); hk_dep[i]=d; hk_need[i]=need; hcount++; }

// static-order recursion (orders 0,1,2): items pre-sorted into a_g
static int rec(int i, ll need){
    nodes_g++;
    if(nodes_g>cap_g) return -1;
    if(need==0) return 1;
    if(i==n_g || need<0) return 0;
    if(suf_g[i]<need) return 0;
    if(S_g.lookahead && suf_g[i]==need){ for(int k=i;k<n_g;k++) pick_g[k]=1; return 1; }
    if(S_g.modprune && !reach_g[(size_t)i*m_g + (int)(need % m_g)]) return 0;
    if(S_g.memo && hfind(need,i)) return 0;
    int incfirst;
    if(S_g.branch==0) incfirst=1; else if(S_g.branch==1) incfirst=0;
    else incfirst = (double)a_g[i] <= S_g.ratio*(double)need;
    int r;
    for(int t=0;t<2;t++){
        int inc = (t==0)? incfirst : !incfirst;
        if(inc){ if(a_g[i]<=need){ pick_g[i]=1; r=rec(i+1,need-a_g[i]); if(r!=0) return r; pick_g[i]=0; } }
        else { r=rec(i+1,need); if(r!=0) return r; }
    }
    if(S_g.memo) hins(need,i);
    return 0;
}

// dynamic-order recursion (orders 3,4): choose next item among unused each node
static int drec(int depth, ll need, ll remsum){
    nodes_g++;
    if(nodes_g>cap_g) return -1;
    if(need==0) return 1;
    if(remsum<need || depth==n_g) return 0;
    int best=-1; ll bscore=0;
    for(int k=0;k<n_g;k++){ if(used_g[k]) continue;
        ll sc;
        if(S_g.order==3){ ll d=need-a_g[k]; sc = d<0? (ll)4e18 : d; }   // closest fit
        else if(S_g.order==4){ sc = a_g[k]<=need ? -a_g[k] : (ll)4e18 + a_g[k]; }       // largest fitting
        else { // learned linear score (lower = pick first); items that don't fit go last
            if(a_g[k]>need){ sc=(ll)4e18; }
            else { double x=(double)a_g[k]/(double)need, f=(double)a_g[k]/(double)remsum;
                   double s=W_g[0]*x + W_g[1]*(1.0-x)*(1.0-x) + W_g[2]*f + W_g[3]*((a_g[k]&1)==(need&1)) + W_g[4]*x*x + W_g[5]*(double)k/n_g;
                   sc=(ll)(s*1e12); }
        }
        if(best<0||sc<bscore){best=k;bscore=sc;}
    }
    if(best<0) return 0;
    // if nothing fits, need>0 cannot be met
    if(a_g[best]>need){
        int any=0; for(int k=0;k<n_g;k++) if(!used_g[k]&&a_g[k]<=need){any=1;break;}
        if(!any) return 0;
    }
    used_g[best]=1; int r;
    int incfirst = S_g.branch==0 ? 1 : (S_g.branch==1 ? 0 : ((double)a_g[best] <= S_g.ratio*(double)need));
    for(int t=0;t<2;t++){
        int inc = (t==0)? incfirst : !incfirst;
        if(inc){ if(a_g[best]<=need){ pick_g[best]=1; r=drec(depth+1,need-a_g[best],remsum-a_g[best]); if(r!=0){ return r;} pick_g[best]=0; } }
        else { r=drec(depth+1,need,remsum-a_g[best]); if(r!=0) return r; }
    }
    used_g[best]=0;
    return 0;
}

static int cmp_desc(const void*x,const void*y){ ll a=((ll*)x)[0], b=((ll*)y)[0]; return a<b?1:(a>b?-1:0); }
static int cmp_asc(const void*x,const void*y){ return -cmp_desc(x,y); }

// a: n items (positive), t: target. strat genes. returns status; nodes_out, witness pick_out (in original indices)
int solve(int n, const ll *a, ll t, int order, int branch, double ratio, int memo, int modprune, int lookahead,
          ll cap, ll *nodes_out, int *pick_out){
    n_g=n; cap_g=cap; nodes_g=0;
    S_g.order=order; S_g.branch=branch; S_g.ratio=ratio; S_g.memo=memo; S_g.modprune=modprune; S_g.lookahead=lookahead;
    // pair (value, original index) for sorting
    ll *pr = malloc(sizeof(ll)*2*n);
    for(int i=0;i<n;i++){ pr[2*i]=a[i]; pr[2*i+1]=i; }
    if(order==0) qsort(pr,n,sizeof(ll)*2,cmp_desc);
    else if(order==1) qsort(pr,n,sizeof(ll)*2,cmp_asc);
    a_g=malloc(sizeof(ll)*n); suf_g=malloc(sizeof(ll)*(n+1)); pick_g=calloc(n,sizeof(int)); used_g=calloc(n,sizeof(int));
    for(int i=0;i<n;i++) a_g[i]=pr[2*i];
    suf_g[n]=0; for(int i=n-1;i>=0;i--) suf_g[i]=suf_g[i+1]+a_g[i];
    reach_g=NULL; m_g=modprune;
    if(modprune && order<=2){
        reach_g=calloc((size_t)(n+1)*m_g,1);
        reach_g[(size_t)n*m_g+0]=1;
        for(int i=n-1;i>=0;i--){ int ai=(int)(a_g[i]%m_g);
            for(int r=0;r<m_g;r++) if(reach_g[(size_t)(i+1)*m_g+r]){ reach_g[(size_t)i*m_g+r]=1; reach_g[(size_t)i*m_g+(r+ai)%m_g]=1; } }
    } else S_g.modprune=0;
    if(memo){ hsize=1<<22; hcount=0; hk_need=malloc(sizeof(ll)*hsize); hk_dep=malloc(sizeof(int)*hsize); memset(hk_dep,0xff,sizeof(int)*hsize); }
    int r;
    if(order<=2) r=rec(0,t); else r=drec(0,t,suf_g[0]);
    *nodes_out=nodes_g;
    for(int i=0;i<n;i++) pick_out[i]=0;
    if(r==1) for(int i=0;i<n;i++) if(pick_g[i]) pick_out[(int)pr[2*i+1]]=1;
    free(pr); free(a_g); free(suf_g); free(pick_g); free(used_g); if(reach_g) free(reach_g);
    if(memo){ free(hk_need); free(hk_dep); }
    return r;
}
