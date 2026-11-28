// SPDX-License-Identifier: MIT
#pragma once
#ifdef _WIN32
#error Supply the original D3D9 gcAPI include directory before native/include on Windows.
#else
#include "orbitersdk.h"
// Native OpenGL uses the add-on's generic graphics path, not D3D9-specific
// particle offsets or PBR tuning. Meshes/animations still use the real SDK.
inline void gcInitialize() {}
inline bool gcEnabled() { return false; }
constexpr int MESHM_ROUGHNESS=1;
inline int gcMeshMaterial(DEVMESHHANDLE mesh, DWORD index, int, const oapi::FVECTOR4* value, bool) {
    auto smooth=*value; smooth.x=1.0f-value->x;
    return oapiSetMaterialEx(mesh,index,MatProp::Smooth,&smooth);
}
#endif

inline int gcMeshMaterial(DEVMESHHANDLE mesh, DWORD index, int prop, const COLOUR4* value, bool set) {
    oapi::FVECTOR4 color={value->r,value->g,value->b,value->a};
    return gcMeshMaterial(mesh,index,prop,&color,set);
}
