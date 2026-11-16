/* cuSKY stage 3 (prototype): in-place probe of a GPU assembly of the dense Schur complement's SDP part (HKM/NT),
 * M_tu += <A_u, X A_t Z^-1> over every sparse constraint pair of each SDP block, by the row-product gather:
 * T_a = rows R_a of A_a Z^-1 (nr_a x n), then M_ab = sum_{f in A_b} v_f sum_q X[r_f, R_a(q)] T_a[q, c_f].
 * Used only by the probe (CUSKY_ASM_PROBE): BRISK's own assembly is unchanged and the probe compares with it. */
#ifndef CUSKY_ASM_H
#define CUSKY_ASM_H
#ifdef __cplusplus
extern "C" {
#endif
typedef struct CuskyAsm CuskyAsm;
CuskyAsm *cusky_asm_create(int m, int nblk);
/* assembling into an external device array of order m (the dense backend's) on device dev (stage 3, CUSKY_GPUASM) */
CuskyAsm *cusky_asm_create_ext(int m, int nblk, double *dM, int dev);
void cusky_asm_destroy(CuskyAsm *A);
int  cusky_asm_has_block(const CuskyAsm *A, int k);
/* constraint data of block k, sparse constraints in BRISK's slist order: global ids con[a], full-expansion entries
 * foff[a]..foff[a+1] (fr, fc, fv), distinct rows roff[a]..roff[a+1] (rows), and per entry the position of its row
 * among the constraint's rows (eq). Uploaded once. Returns 0 or nonzero on failure. */
int  cusky_asm_block_data(CuskyAsm *A, int k, int n, int ns, const int *con, const int *foff, const int *fr, const int *fc,
                          const double *fv, const int *eq, const int *roff, const int *rows);
/* the dense constraints of SDP block k, after its sparse data (cusky_asm_block_data, ns may be 0): nd matrices Ad
 * (n x n each, column-major, full, BRISK's B->Ad), their global ids dcon[a], and BRISK's low-rank forms (drk[a] = r > 0:
 * A_a = sum_k drS[a][k] w_k w_k', w_k the columns of drW[a], n x r; drk may be NULL). BRISK's phase 2 on the device:
 * G_a = X A_a Z^-1 by two DSYMMs (or the low-rank form), <A_b, G_a> for every sparse b by a gather, and the dense-dense
 * pairs by one DGEMM over the n^2 entries. Uploaded once. Returns 0, or nonzero on failure (no device room). */
int  cusky_asm_dense_data(CuskyAsm *A, int k, int nd, const int *dcon, const double *Ad, const int *drk,
                          const double *const *drW, const double *const *drS);
/* LP block k: n variables; variable p's global constraint ids lp_con[lp_ptr[p] .. lp_ptr[p+1]) and values lp_val. Each
 * pair a <= b of a variable's list adds v_a v_b d_p to M[max, min], d_p = x_p z_p^-1. The pairs are grouped by entry of
 * M once on the host (sorted by entry, stable in p) and summed in that order: deterministic, no atomics. *npairs gets
 * the number of pairs. Returns 0; 2 when there are more pairs than CUSKY_ASM_LPMAX (default 2e8); 1 on failure. */
int  cusky_asm_lp_data(CuskyAsm *A, int k, int n, const int *lp_ptr, const int *lp_con, const double *lp_val, long long *npairs);
int  cusky_asm_has_lp(const CuskyAsm *A, int k);
/* adds LP block k's term for these x and z^-1 (vectors of length n) into the device M (lower triangle) */
int  cusky_asm_lp(CuskyAsm *A, int k, const double *x, const double *zi, double *t_upload, double *t_kernels);
int  cusky_asm_zero(CuskyAsm *A);
/* adds block k's pairs (sparse-sparse, and dense-sparse and dense-dense when it has dense constraints) into the device M
 * (lower triangle) for this X and Z^-1 (n x n, column-major); times in s */
/* (b33) the assemblies return 0, or 1 after a device failure (M is then not valid: BRISK's CPU assembly) */
int  cusky_asm_block(CuskyAsm *A, int k, const double *X, const double *Zi, double *t_upload, double *t_kernels);
/* compares the device M with the host M (lower triangle, column-major, ld m): max |dM_ij| / sqrt(|M_ii M_jj|),
 * max |dM_ij|, max |M_ij| (host), and the number of entries that differ by more than 1e-6 of sqrt(|M_ii M_jj|) */
void cusky_asm_compare(CuskyAsm *A, const double *Mhost, double *max_scaled, double *max_abs, double *max_ref, long *n_bad);
#ifdef __cplusplus
}
#endif
#endif
