#include <float.h>
#include <limits.h>
#include <gmp.h>
/* Exact symmetric elimination for a borderline small block, including zero pivots. */
static int cusky_exact_psd(int n, const SpSym *C) {
    if (n > 64) return 0;
    mpq_t *s = calloc((size_t)n*n,sizeof(*s));
    if (!s) return 0;
    for (int i=0;i<n*n;++i) mpq_init(s[i]);
    for (int q=0;q<C->nnz;++q) {
        int i=C->row[q],j=C->col[q];
        mpq_set_d(s[i*n+j],C->val[q]); mpq_set(s[j*n+i],s[i*n+j]);
    }
    mpq_t f,t; mpq_inits(f,t,NULL); int ok=1;
    for (int k=0;k<n && ok;++k) {
        int sign=mpq_sgn(s[k*n+k]);
        if (sign<0) { ok=0; break; }
        for (int i=k+1;i<n;++i) {
            if (!sign) { if(mpq_sgn(s[i*n+k])) ok=0; continue; }
            mpq_div(f,s[i*n+k],s[k*n+k]);
            for (int j=i;j<n;++j) {
                mpq_mul(t,f,s[j*n+k]); mpq_sub(s[j*n+i],s[j*n+i],t);
            }
        }
    }
    for(int i=0;i<n*n;++i) mpq_clear(s[i]);
    free(s); mpq_clears(f,t,NULL); return ok;
}
static int cusky_negative_ray(const SpSym *C,const double *v) {
    mpq_t sum,a,b; mpq_inits(sum,a,b,NULL);
    for(int q=0;q<C->nnz;++q) {
        int i=C->row[q],j=C->col[q];
        mpq_set_d(a,v[i]); mpq_set_d(b,v[j]); mpq_mul(a,a,b);
        mpq_set_d(b,C->val[q]); mpq_mul(a,a,b);
        if(i!=j) mpq_mul_2exp(a,a,1);
        mpq_add(sum,sum,a);
    }
    int neg=mpq_sgn(sum)<0; mpq_clears(sum,a,b,NULL); return neg;
}
static void solve_m0(Problem *P, Result *R, double **X) {
    memset(R,0,sizeof(*R)); R->status=ST_OPTIMAL;
    for(int k=0;k<P->nblk;++k) {
        const Block *B=&P->blk[k]; const SpSym *C=&B->C; int n=B->n;
        double norm=0; int off=0;
        for(int q=0;q<C->nnz;++q) {
            int i=C->row[q],j=C->col[q]; double a=C->val[q];
            if (i==j && a<0) {
                X[k][B->type==BLK_LP ? (size_t)i : i+(size_t)n*i]=1;
                R->status=ST_DINFEAS; R->pobj=a; return;
            }
            norm=fmax(norm,fabs(a)); off|=(i!=j);
        }
        if(!off) continue;
        double *A=calloc((size_t)n*n,sizeof(double)), *e=malloc(n*sizeof(double));
        if(!A || !e) { free(A); free(e); R->status=ST_NUMERIC; continue; }
        for(int q=0;q<C->nnz;++q) {
            int i=C->row[q],j=C->col[q]; A[i+(size_t)n*j]=A[j+(size_t)n*i]=C->val[q];
        }
        int lw=-1,info; double w=0;
        BL(dsyev_)("V","L",&n,A,&n,e,&w,&lw,&info);
        if(!info && w>0 && w<INT_MAX) {
            lw=(int)w+1; double *work=malloc(sizeof(double)*lw);
            if(!work) { free(A); free(e); R->status=ST_NUMERIC; continue; }
            BL(dsyev_)("V","L",&n,A,&n,e,work,&lw,&info); free(work);
        } else info=1;
        if(info || !isfinite(e[0])) R->status=ST_NUMERIC;
        else if(e[0]<=16.0*n*(double)n*DBL_EPSILON*norm) {
            if(cusky_negative_ray(C,A)) {
                for(int j=0;j<n;++j) for(int i=0;i<n;++i) X[k][i+(size_t)n*j]=A[i]*A[j];
                R->status=ST_DINFEAS; R->pobj=e[0]; free(A); free(e); return;
            }
            if(!cusky_exact_psd(n,C)) R->status=ST_NUMERIC;
        }
        free(A); free(e);
    }
}
