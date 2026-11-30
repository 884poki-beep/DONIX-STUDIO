// DONIX adapter for WORLD (Masanori Morise, modified BSD).
#include <algorithm>
#include <cmath>
#include <vector>
#include <stdexcept>
#include <cstdio>
#include "world/harvest.h"
#include "world/dio.h"
#include "world/stonemask.h"
#include "world/cheaptrick.h"
#include "world/d4c.h"
#include "world/synthesis.h"
#ifndef DONIX_WORLD_TEST
#include <jni.h>
#endif
namespace {
constexpr int fs=22050;
constexpr double frame=5.0,pi=3.141592653589793;
double limit(double x,double a,double b){return std::max(a,std::min(b,x));}
std::vector<float> render(const std::vector<double>& x,int length,double pitch,double vib,double clarity){
 if(x.size()<1103||x.size()>66150||length<1||length>661500||!std::isfinite(pitch)||pitch<45||pitch>2200||!std::isfinite(vib)||!std::isfinite(clarity))throw std::runtime_error("Invalid WORLD input: note max 30 s, F0 45-2200 Hz");
 int n=static_cast<int>(x.size()),frames=GetSamplesForHarvest(fs,n,frame);
 std::vector<double> time(frames),f0(frames);
 HarvestOption ho;InitializeHarvestOption(&ho);ho.frame_period=frame;ho.f0_floor=65;ho.f0_ceil=1100;
 Harvest(x.data(),n,fs,&ho,time.data(),f0.data());
 auto count=[&](){int c=0;for(double q:f0)if(std::isfinite(q)&&q>=65&&q<=1100)++c;return c;};
 if(count()<3){
  DioOption opt;InitializeDioOption(&opt);opt.frame_period=frame;opt.f0_floor=65;opt.f0_ceil=1100;
  frames=GetSamplesForDIO(fs,n,frame);time.resize(frames);f0.resize(frames);
  Dio(x.data(),n,fs,&opt,time.data(),f0.data());
  std::vector<double> refined(frames);StoneMask(x.data(),n,fs,time.data(),f0.data(),frames,refined.data());f0.swap(refined);
 }
 std::vector<int> good;for(int i=0;i<frames;i++)if(std::isfinite(f0[i])&&f0[i]>=65&&f0[i]<=1100)good.push_back(i);
 if(good.size()<3)throw std::runtime_error("WORLD could not find a voiced vowel");
 CheapTrickOption co;InitializeCheapTrickOption(fs,&co);co.f0_floor=65;co.fft_size=GetFFTSizeForCheapTrick(fs,&co);
 int fft=co.fft_size,bins=fft/2+1;
 std::vector<std::vector<double>> spec(frames,std::vector<double>(bins)),ap(frames,std::vector<double>(bins));
 std::vector<double*> sp(frames),av(frames);
 for(int i=0;i<frames;i++){sp[i]=spec[i].data();av[i]=ap[i].data();}
 CheapTrick(x.data(),n,fs,time.data(),f0.data(),frames,&co,sp.data());
 D4COption d;InitializeD4COption(&d);D4C(x.data(),n,fs,time.data(),f0.data(),frames,fft,&d,av.data());
 double clean=limit(clarity/100,0,1);
 for(int i:good)for(int k=0;k<bins;k++){spec[i][k]=std::isfinite(spec[i][k])?std::max(1e-12,spec[i][k]):1e-12;ap[i][k]=limit((std::isfinite(ap[i][k])?ap[i][k]:.5)*(1-.45*clean),.001,.999);}
 int padding=fs/50,ny=length+2*padding,nf=static_cast<int>(std::ceil(ny*1000.0/fs/frame))+2;
 std::vector<double> target(nf),audio(ny);
 std::vector<const double*> ss(nf),aa(nf);
 for(int i=0;i<nf;i++){
  double t=std::max(0.0,i*frame/1000.0-padding/static_cast<double>(fs));
  double u=limit(t/std::max(.001,length/static_cast<double>(fs)),0,1);
  int source=good[static_cast<size_t>(std::round(u*(good.size()-1)))];
  double mod=std::sin(2*pi*5.4*t)*.018*limit(vib/100,0,1)*limit((t-.12)*5,0,1);
  target[i]=pitch*(1+mod);ss[i]=sp[source];aa[i]=av[source];
 }
 Synthesis(target.data(),nf,ss.data(),fft,aa.data(),frame,fs,ny,audio.data());
 std::vector<float> out(length);double peak=0;
 for(int i=0;i<length;i++){double v=audio[i+padding];if(!std::isfinite(v))throw std::runtime_error("Non-finite WORLD output");peak=std::max(peak,std::abs(v));out[i]=static_cast<float>(v);}
 if(peak<1e-8)throw std::runtime_error("Silent WORLD output");
 double scale=std::min(1.0,.9/peak);for(float& v:out)v=static_cast<float>(v*scale);
 return out;
}
}
#ifdef DONIX_WORLD_TEST
int main(){
 try{
  std::vector<double> x(fs/2);for(size_t i=0;i<x.size();i++){double t=i/static_cast<double>(fs);for(int h=1;h<=12;h++)x[i]+=.3/h*std::sin(2*pi*220*h*t);}
  for(double pitch:{220.0,330.0,440.0}){
   auto y=render(x,fs,pitch,0,80);double xy=0,xx=0,yy=0;int lag=static_cast<int>(std::round(fs/pitch));
   for(int i=fs/4;i<3*fs/4;i++){double a=y[i],b=y[i+lag];xy+=a*b;xx+=a*a;yy+=b*b;}
   double corr=xy/std::sqrt(std::max(1e-12,xx*yy));
   if(y.size()!=fs||xx<.01||corr<.50)throw std::runtime_error("WORLD pitch smoke test failed");
   std::printf("WORLD %.0f Hz energy %.5f period correlation %.4f\n",pitch,xx,corr);
  }return 0;
 }catch(const std::exception& e){std::fprintf(stderr,"%s\n",e.what());return 1;}
}
#else
extern "C" JNIEXPORT jfloatArray JNICALL Java_jp_donix_studio_MainActivity_nativeWorld(JNIEnv* env,jclass,jfloatArray input,jint length,jdouble pitch,jdouble vib,jdouble clarity){
 try{
  if(!input)throw std::runtime_error("No WORLD source");
  jsize n=env->GetArrayLength(input);if(n<1103||n>66150)throw std::runtime_error("WORLD source length");
  std::vector<float> raw(n);env->GetFloatArrayRegion(input,0,n,raw.data());if(env->ExceptionCheck())return nullptr;
  std::vector<double> x(n);for(int i=0;i<n;i++){if(!std::isfinite(raw[i]))throw std::runtime_error("Invalid waveform");x[i]=raw[i];}
  auto y=render(x,length,pitch,vib,clarity);
  jfloatArray result=env->NewFloatArray(length);if(!result)return nullptr;
  env->SetFloatArrayRegion(result,0,length,y.data());return result;
 }catch(const std::exception& e){jclass cls=env->FindClass("java/lang/IllegalArgumentException");if(cls)env->ThrowNew(cls,e.what());return nullptr;}
 catch(...){jclass cls=env->FindClass("java/lang/IllegalStateException");if(cls)env->ThrowNew(cls,"WORLD synthesis failed");return nullptr;}
}
#endif
