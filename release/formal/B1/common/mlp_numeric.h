#pragma once
#include <stdint.h>
#include "numeric_config.h"
static inline int mlp_clip(int x) { return x<0?0:(x>255?255:x); }
static inline int mlp_encode(int x) {return mlp_clip(x)>>MLP_SHIFT;}
static inline int mlp_sigmoid(int64_t a) {
 int64_t idx=(a/MLP_SCALE)<<MLP_SHIFT;
 return mlp_lut[idx>255?255:(int)idx]>>MLP_SHIFT;
}
static inline int mlp_soft(const int *x,const int *w) {
 int h[2];
 for(int j=0;j<2;j++) {
  int64_t a=(int64_t)mlp_encode(w[j])*MLP_SCALE;
  for(int i=0;i<7;i++) a+=(int64_t)mlp_encode(x[i])*mlp_encode(w[2+2*i+j]);
  h[j]=mlp_sigmoid(a);
 }
 return (int)(((int64_t)mlp_encode(w[16])*MLP_SCALE+(int64_t)mlp_encode(w[17])*h[0]+(int64_t)mlp_encode(w[18])*h[1])/MLP_SCALE)<<MLP_SHIFT;
}
