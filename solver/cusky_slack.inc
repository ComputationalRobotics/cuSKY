/* Reconstruct each upper-triangular column with one accumulator per row.
 * Column bucketing bounds workspace by nnz plus block order, including for
 * compressed clique and arrow blocks. O stores consecutive blocks. */
void cusky_zbuild(const PSOrig *O, const int *hub, double **Z, const double *y,
                  int split, double *zs, const int *qe, int ne) {
    if (zs) memset(zs,0,sizeof(*zs)*ne);
    size_t first=0;
    for (int k=0;k<O->nblk;++k) {
        size_t end=first;
        while (end<O->nnz && O->blk[end]==k) ++end;
        int n=abs(O->bs[k]);
        if (k!=split && !Z[k]) { first=end; continue; }
        if (k==split && !zs) { first=end; continue; }
        if (k!=split) memset(Z[k],0,sizeof(double)*ps_zlen(O,hub,k));
        size_t *offset=pcalloc((size_t)n+1,sizeof(*offset));
        size_t *next=pmalloc(sizeof(*next)*((size_t)n+1));
        size_t *order=pmalloc(sizeof(*order)*(end-first+1));
        CuskySum *sum=pcalloc((size_t)n+1,sizeof(*sum));
        for(size_t q=first;q<end;++q) ++offset[O->jj[q]+1];
        for(int j=0;j<n;++j) offset[j+1]+=offset[j];
        memcpy(next,offset,n*sizeof(*next));
        for(size_t q=first;q<end;++q) order[next[O->jj[q]]++]=q;
        for(int j=0;j<n;++j) {
            for(size_t t=offset[j];t<offset[j+1];++t) {
                size_t q=order[t];
                cusky_sum_product(&sum[O->ii[q]],O->v[q],O->con[q]<0 ? 1.0 : -y[O->con[q]],0);
            }
            for(size_t t=offset[j];t<offset[j+1];++t) {
                size_t q=order[t]; int i=O->ii[q];
                if (!sum[i].count && !sum[i].heap) continue;
                double v=(double)cusky_sum_take(&sum[i]);
                if (k==split) zs[qe[q]]=v;
                else if (O->bs[k]<0) Z[k][i]=v;
                else if (hub && hub[k]>=0) {
                    int h=hub[k], u=i==h?j:i;
                    if (i==j) { if(i==h) Z[k][0]=v; }
                    else Z[k][u<h?u+1:u]=v;
                } else { Z[k][i+(size_t)j*n]=v; Z[k][j+(size_t)i*n]=v; }
            }
        }
        free(sum); free(order); free(next); free(offset); first=end;
    }
}
