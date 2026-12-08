#include <cstdio>
#include "../../common/mlp_numeric.h"
#include "../../tests/vectors.h"
int mlp(int,int,const int*,const int*,int*);
int main() {
 int out[64]={0}; int fails=0;
 if(mlp(1,1,tv_w[0],tv_x,out)!=-3) fails++;
 if(mlp(2,1,tv_w[0],tv_x,out)!=-1) fails++;
 for(int k=0;k<5;k++) {
  if(mlp(0,0,tv_w[k],tv_x,out)) fails++;
  int ns[]={1,7,64};
  for(int t=0;t<3;t++) {
   for(int i=0;i<64;i++) out[i]=123456789;
   if(mlp(1,ns[t],tv_w[k],tv_x,out)) fails++;
   for(int i=0;i<ns[t];i++) if(out[i]!=tv_y[k][i]||out[i]!=mlp_soft(tv_x+7*i,tv_w[k])) {printf("Mismatch %d %d: %d != %d\n",k,i,out[i],tv_y[k][i]); fails++;}
  }
 }
 int edge[448]={0};
 for(int k=0;k<2;k++) {
  for(int i=0;i<448;i++) edge[i]=k?255:0;
  mlp(0,0,tv_w[2],edge,out);mlp(1,64,tv_w[2],edge,out);
  for(int i=0;i<64;i++) if(out[i]!=mlp_soft(edge+7*i,tv_w[2])) fails++;
 }
 if(tv_y[1][0]!=128) fails++;
 if(mlp(1,0,tv_w[0],tv_x,out)!=-2) fails++;
 if(mlp(1,65,tv_w[0],tv_x,out)!=-2) fails++;
 printf("FORMAL + RELOAD TEST %s: %d failures\n",fails?"FAIL":"PASS",fails);
 return fails?1:0;
}
