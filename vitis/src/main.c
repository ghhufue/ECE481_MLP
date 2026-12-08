#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <limits.h>
#include "xparameters.h"
#include "xuartps_hw.h"
#include "xtime_l.h"
#include "xil_cache.h"
#include "xmlp.h"
#include "mlp_numeric.h"
static XMlp ip;
static int w[19],x[448],y[64],loaded;
static char line[512];
static int get_line(void) {
 unsigned n=0; int overflow=0; XTime start,now; XTime_GetTime(&start);
 for(;;) {
  if(XUartPs_IsReceiveData(STDIN_BASEADDRESS)) {
   char c=(char)XUartPs_ReadReg(STDIN_BASEADDRESS,XUARTPS_FIFO_OFFSET);
   if(c=='\r') continue;
   if(c=='\n') { line[n]=0; return overflow?-2:0; }
   if(n<sizeof(line)-1) line[n++]=c; else overflow=1;
  }
  XTime_GetTime(&now); if(now-start>5*COUNTS_PER_SECOND) return n?-3:-1;
 }
}
static int parse(char *p,int *v,int n) {
 for(int i=0;i<n;i++) { char *e; errno=0; long z=strtol(p,&e,10); if(e==p||errno||z<INT_MIN||z>INT_MAX) return -1; v[i]=(int)z;p=e; }
 while(*p==' '||*p=='\t') p++;
 return *p?-1:0;
}
static int wait_ip(void) {
 XTime a,b; XTime_GetTime(&a);
 while(!XMlp_IsDone(&ip)) { XTime_GetTime(&b); if(b-a>COUNTS_PER_SECOND) return -99; }
 return (int)XMlp_Get_return(&ip);
}
int main(void) {
 Xil_ICacheEnable(); Xil_DCacheEnable();
 setvbuf(stdout,NULL,_IONBF,0);
 if(XMlp_Initialize(&ip,XPAR_MLP_0_DEVICE_ID)!=XST_SUCCESS) return 1;
 printf("READY MLP2 FORMAL_V1 bits=%d frac=%d ticks_per_second=%lu\n",MLP_BITS,MLP_FRAC,(unsigned long)COUNTS_PER_SECOND);
 for(;;) {
  int rc=get_line(); if(rc==-1) continue; if(rc) {printf("ERR LINE\n");continue;}
  if(!strcmp(line,"PING")) {printf("PONG MLP2 %d %d %lu\n",MLP_BITS,MLP_FRAC,(unsigned long)COUNTS_PER_SECOND);continue;}
  if(line[0]=='W'&&line[1]==' ') {
   int tmp[19],bad=0;
   if(parse(line+2,tmp,19)) {printf("ERR WEIGHTS\n");continue;}
   for(int i=0;i<19;i++) if(tmp[i]<MLP_MIN||tmp[i]>MLP_MAX) bad=1;
   if(bad) {printf("ERR RANGE\n");continue;}
   loaded=0; XMlp_Write_weights_Words(&ip,0,(word_type*)tmp,19); XMlp_Set_op(&ip,0); XMlp_Start(&ip); rc=wait_ip();
   if(rc) {printf("ERR HW %d\n",rc);continue;}
   memcpy(w,tmp,sizeof(w));loaded=1;printf("OK W\n");continue;
  }
  if(line[0]=='R'&&line[1]==' ') {
   int a[5];
   if(parse(line+2,a,5)||a[0]<0||a[0]>1||a[1]<0||a[2]<1||a[2]>64||a[4]<0||a[4]>1||!loaded||a[3]!=128||a[4]!=1) {printf("ERR REQUEST\n");continue;}
   int n=a[2],bad=0; printf("OK DATA\n");
   for(int s=0;s<n;s++) {
    if(get_line()||parse(line,x+7*s,7)) {bad=1;break;}
    for(int i=0;i<7;i++) if(x[7*s+i]<MLP_MIN||x[7*s+i]>MLP_MAX) bad=1;
   }
   if(bad) {printf("ERR DATA\n");continue;}
   XTime t0,t1;XTime_GetTime(&t0);
   if(a[0]==0) {for(int s=0;s<n;s++) y[s]=mlp_soft(x+7*s,w);rc=0;}
   else {
    XMlp_Write_inputs_Words(&ip,0,(word_type*)x,7*n); XMlp_Set_op(&ip,1);XMlp_Set_n(&ip,n);XMlp_Start(&ip);rc=wait_ip();
    if(!rc) XMlp_Read_outputs_Words(&ip,0,(word_type*)y,n);
   }
   XTime_GetTime(&t1);
   if(rc) {printf("ERR HW %d\n",rc);continue;}
   for(int s=0;s<n;s++) printf("Y %d %d %d %d\n",a[1],s,y[s],a[4]?y[s]>=a[3]:y[s]>a[3]);
   printf("T %d %llu\n",a[1],(unsigned long long)(t1-t0));continue;
  }
  printf("ERR COMMAND\n");
 }
}

