#define WIN32_LEAN_AND_MEAN
#include <winsock2.h>
#include <ws2tcpip.h>
#pragma comment(lib,"Ws2_32.lib")
#include "llama.h"
#include <windows.h>
#include <cstdio>
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstring>
#include <cstdlib>
#define BIND(lib,fn) auto fn=(decltype(&::fn))GetProcAddress(lib,#fn); if(!fn){fprintf(stderr,"missing %s",#fn);exit(2);}
using clock1=std::chrono::steady_clock;
double now(){return std::chrono::duration<double>(clock1::now().time_since_epoch()).count();}

#include <psapi.h>
#include "reader.h"
bool enabled;
struct Weight { unsigned char *base; size_t stride; };
Weight weights[43][3];
int visits[43],last[43][256];
int dispatch(int phase,ggml_tensor *out){
    if(phase)return 0;
    auto w=out->src[0], ids=out->src[2];
    int layer=-1;
    if(sscanf(w->name,"blk.%d.",&layer)!=1 || layer<0 || layer>=43)return 0;
    if(!visits[layer] && layer==0)fprintf(stderr,"HOOK %s %lld %lld\n",w->name,ids->ne[0],w->ne[2]);
    int op=strstr(w->name,".ffn_gate_exps.")?0:strstr(w->name,".ffn_up_exps.")?1:
           strstr(w->name,".ffn_down_exps.")?2:-1;
    if(op<0 || w->ne[2]!=256 || ids->type!=GGML_TYPE_I32 || ids->ne[1]!=1)return 0;
    auto row=weights[layer];
    bool first=!row[op].base;
    row[op]={(unsigned char*)w->data,w->nb[2]};
    if(first && layer==0)fprintf(stderr,"WEIGHT %s %zu\n",w->name,w->nb[2]);
    if(op!=0)return 0;
    int step=++visits[layer];
    if(!enabled || !row[1].base || !row[2].base)return 0;
    for(int i=0;i<ids->ne[0];i++){
        int id;
        memcpy(&id,(unsigned char*)ids->data+i*ids->nb[0],sizeof id);
        if(id<0 || id>=256 || (last[layer][id] && step-last[layer][id]<4))continue;
        last[layer][id]=step;
        Pages pages;
        for(int k=0;k<3;k++){
            pages.parts[k]={row[k].base+id*row[k].stride,row[k].stride};
        }
        reader.submit(pages,true);
    }
    return 0;
}
int main(int argc,char**argv){
 if(argc!=4 || (strcmp(argv[3],"0") && strcmp(argv[3],"1")))return 1;
 enabled=atoi(argv[3]);
 double begin=now();
 SetDllDirectoryA(argv[1]);auto b=LoadLibraryA("ggml-base.dll"),g=LoadLibraryA("ggml.dll"),m=LoadLibraryA("llama.dll");
 BIND(g,ggml_backend_load_all_from_path);ggml_backend_load_all_from_path(argv[1]);
 BIND(b,ggml_backend_tensor_get);BIND(b,ggml_backend_tensor_set);
 BIND(g,ggml_backend_dev_by_type);BIND(b,ggml_backend_dev_buffer_type);
 BIND(m,llama_model_default_params);BIND(m,llama_context_default_params);BIND(m,llama_model_load_from_file);BIND(m,llama_init_from_model);BIND(m,llama_model_get_vocab);BIND(m,llama_tokenize);BIND(m,llama_batch_get_one);BIND(m,llama_decode);BIND(m,llama_get_logits_ith);BIND(m,llama_vocab_n_tokens);BIND(m,llama_token_to_piece);BIND(m,llama_vocab_is_eog);
 auto cpu=GetModuleHandleA("ggml-cpu.dll");
 auto install=cpu?(void(*)(decltype(&dispatch)))GetProcAddress(cpu,"set_expert_callback"):nullptr;
 if(!install){fprintf(stderr,"Missing ggml-cpu.dll export set_expert_callback\n");return 11;}
 install(dispatch);
 auto mp=llama_model_default_params();mp.n_gpu_layers=99;
 llama_model_tensor_buft_override ov[]={{"blk\\.[0-9]+\\.ffn_(up|down|gate_up|gate)_exps",ggml_backend_dev_buffer_type(ggml_backend_dev_by_type(GGML_BACKEND_DEVICE_TYPE_CPU))},{nullptr,nullptr}};mp.tensor_buft_overrides=ov;
 PROCESS_MEMORY_COUNTERS_EX usage={};
 auto model=llama_model_load_from_file(argv[2],mp);if(!model)return 5;
 GetProcessMemoryInfo(GetCurrentProcess(),(PROCESS_MEMORY_COUNTERS*)&usage,sizeof usage);
 fprintf(stderr,"LOAD peakWS=%.2f private=%.2f MiB\n",usage.PeakWorkingSetSize/1048576.,usage.PrivateUsage/1048576.);
 auto cp=llama_context_default_params();cp.n_ctx=2048;cp.n_batch=128;cp.n_ubatch=64;cp.n_threads=4;cp.n_threads_batch=4;
 auto ctx=llama_init_from_model(model,cp);if(!ctx)return 6;
 auto v=llama_model_get_vocab(model);llama_token toks[128];
 BIND(m,llama_memory_clear);BIND(m,llama_get_memory);


 
  char input[32768];

  if(enabled)reader.start();
  puts("CHAT");fflush(stdout);
  while(fgets(input,sizeof input,stdin)){
   if(!strcmp(input,"/quit\n"))break;
   llama_memory_clear(llama_get_memory(ctx),true);
   llama_token prompt[1792];
   for(char *p=input;*p;p++)if(*p==30)*p='\n';
   int n=llama_tokenize(v,input,strlen(input),prompt,1792,true,true);
   if(n<1||n>1792){puts("TOO_LONG");fflush(stdout);continue;}
   for(int k=0;k<n-1;k++)if(llama_decode(ctx,llama_batch_get_one(prompt+k,1)))return 8;
   int next=prompt[n-1];
   double previous=0;
   for(int i=0;i<32;i++){
    if(llama_decode(ctx,llama_batch_get_one(&next,1)))return 8;
    double stamp=now();
    if(i)printf("TIME %.3f\n",(stamp-previous)*1000);
    previous=stamp;
    auto logits=llama_get_logits_ith(ctx,-1);
    next=std::max_element(logits,logits+llama_vocab_n_tokens(v))-logits;
    if(llama_vocab_is_eog(v,next))break;
    char piece[8192];
    int len=llama_token_to_piece(v,next,piece,sizeof piece,0,false);
    if(len<0)return 70;
    printf("P ");
    for(int j=0;j<len;j++)printf("%02x",(unsigned char)piece[j]);
    printf("\n");fflush(stdout);
   }
   puts("DONE");fflush(stdout);
  }
 reader.finish();
 fprintf(stderr,"VISITS %d %d PREFETCH %d ERR %d\n",visits[0],visits[42],reader.issued.load(),reader.errors.load());
 if(*std::max_element(visits,visits+43)==0 || (enabled && !reader.issued.load())){
    fprintf(stderr,"No eligible routes or prefetch calls. Check tensor layout and prompt length.\n");
    return 12;
 }
 if(reader.errors.load())return 13;
 return 0;
}
