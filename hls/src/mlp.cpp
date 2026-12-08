#include "../../common/mlp_numeric.h"
#include <ap_int.h>
#ifndef MLP_OPT
#define MLP_OPT 0
#endif
int mlp(int op,int n,const int weights[19],const int inputs[448],int outputs[64]) {
#pragma HLS INTERFACE s_axilite port=return bundle=CTRL
#pragma HLS INTERFACE s_axilite port=op bundle=CTRL
#pragma HLS INTERFACE s_axilite port=n bundle=CTRL
#pragma HLS INTERFACE s_axilite port=weights bundle=CTRL
#pragma HLS INTERFACE s_axilite port=inputs bundle=CTRL
#pragma HLS INTERFACE s_axilite port=outputs bundle=CTRL
 static ap_uint<MLP_BITS> w[19];
 static bool loaded=false;
#if MLP_OPT >= 2
#pragma HLS ARRAY_PARTITION variable=w complete
#endif
 if(op==0) { for(int i=0;i<19;i++) w[i]=mlp_encode(weights[i]); loaded=true; return 0; }
 if(op!=1) return -1;
 if(n<1||n>64) return -2;
 if(!loaded) return -3;
 samples: for(int s=0;s<n;s++) {
#pragma HLS LOOP_TRIPCOUNT min=1 max=64
  int h[2];
  hidden: for(int j=0;j<2;j++) {
   int64_t a=(int64_t)w[j]*MLP_SCALE;
   mac: for(int i=0;i<7;i++) {
#if MLP_OPT == 1
#pragma HLS PIPELINE II=1
#elif MLP_OPT >= 2
#pragma HLS UNROLL
#endif
    ap_uint<MLP_BITS> x=mlp_encode(inputs[7*s+i]);
    ap_uint<2*MLP_BITS> p=x*w[2+2*i+j];
    a+=(int64_t)p;
   }
   h[j]=mlp_sigmoid(a);
  }
  outputs[s]=(int)(((int64_t)w[16]*MLP_SCALE+(int64_t)w[17]*h[0]+(int64_t)w[18]*h[1])/MLP_SCALE)<<MLP_SHIFT;
 }
 return 0;
}

