// SPDX-License-Identifier: MIT
#pragma once
#ifdef _WIN32
#include <Orbitersdk.h>
#else
#include "NativeVesselAPI.h"
#include "Production/FlightKeys.h"
#include "Production/NativeInterpreterSdk.h"
#include "MFDAPI.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <strings.h>
#include <cstdint>
#include <type_traits>
#ifdef M_E
#undef M_E
#endif
template<class A,class B> inline std::common_type_t<A,B> min(A a,B b){return std::min<std::common_type_t<A,B>>(a,b);}
template<class A,class B> inline std::common_type_t<A,B> max(A a,B b){return std::max<std::common_type_t<A,B>>(a,b);}
using DWORD=oapi::UInt32;
using UINT=oapi::UInt;
using WORD=std::uint16_t;
using BYTE=std::uint8_t;
using HINSTANCE=void*;
using HWND=void*;
using WPARAM=std::uintptr_t;
using LPARAM=std::intptr_t;
using BOOL=int;
#define TRUE 1
#define FALSE 0
#define CALLBACK
// Legacy entry points stay private; only the checked native bootstrap is exported.
#define DLLCLBK static
#define strnicmp strncasecmp
#define stricmp strcasecmp
#endif

#ifndef _WIN32
inline OBJHANDLE oapiGetBaseByName(OBJHANDLE planet,char* name) {
    for(DWORD i=0;i<oapiGetBaseCount(planet);++i) {
        auto base=oapiGetBaseByIndex(planet,i); char candidate[256]{};
        oapiGetObjectName(base,candidate,sizeof(candidate));
        if(!strcasecmp(candidate,name))return base;
    }
    return nullptr;
}
inline void oapiGetBaseEquPos(OBJHANDLE base,double* lng,double* lat,double* rad=nullptr) {
    VECTOR3 pos; oapiGetGlobalPos(base,&pos); double radius;
    oapiGlobalToEqu(oapiGetBasePlanet(base),pos,lng,lat,rad?rad:&radius);
}
void NativeToggleControls(OBJHANDLE);
#endif

#ifndef _WIN32
inline void oapiGetEngineStatus(OBJHANDLE handle,ENGINESTATUS* status) {
    auto* vessel=oapiGetVesselInterface(handle);*status={};if(!vessel)return;
    status->main=vessel->GetThrusterGroupLevel(THGROUP_MAIN)-vessel->GetThrusterGroupLevel(THGROUP_RETRO);
    status->hover=vessel->GetThrusterGroupLevel(THGROUP_HOVER);
    status->attmode=vessel->GetAttitudeMode()==RCS_LIN?1:0;
}
#define sscanf_s sscanf
#endif
