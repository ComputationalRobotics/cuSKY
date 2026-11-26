#ifndef CUSKY_STAGE_ASM_H
#define CUSKY_STAGE_ASM_H

#ifdef __cplusplus
extern "C" {
#endif
#include "brisk.h"

typedef struct CuskyStageAsm CuskyStageAsm;
CuskyStageAsm *cusky_stage_create(const Problem *problem, SChol *factor, CliqueTab **tables);
int cusky_stage_covers(const CuskyStageAsm *plan, int block);
int cusky_stage_run(CuskyStageAsm *plan, const double **x, const double **zi, double *panels);
void cusky_stage_destroy(CuskyStageAsm *plan);
#ifdef __cplusplus
}
#endif
#endif
