// SPDX-License-Identifier: MIT
#include "Production/NativeVesselFactory.h"
namespace {
int nativeVesselCount=0;
VESSEL* CreateNativeVessel(OBJHANDLE handle,int model) {
#ifdef NATIVE_MODULE_RESOURCE_HOOKS
    if(!nativeVesselCount)InitModule(nullptr);
#endif
    auto* vessel=ovcInit(handle,model);++nativeVesselCount;return vessel;
}
void DestroyNativeVessel(VESSEL* vessel) {
#ifdef SPACEX_NATIVE_CONTROL_DIALOG
    NativeReleaseControls(vessel->GetHandle());
#endif
#ifdef SPACEX_NATIVE_SOUND
    native_sound::release(vessel->GetHandle());
#endif
    ovcExit(vessel);--nativeVesselCount;
#ifdef NATIVE_MODULE_RESOURCE_HOOKS
    if(!nativeVesselCount)ExitModule(nullptr);
#endif
}
}
using NativeFactory=orbiter::native::VesselFactory<CreateNativeVessel,DestroyNativeVessel>;
namespace {
const OrbiterNativeModuleDescriptor nativeModule{
    sizeof(OrbiterNativeModuleDescriptor), ORBITER_NATIVE_BOOTSTRAP_VERSION,
    sizeof(void*), ORBITER_NATIVE_VESSEL, "SpaceX native vessel",
    ORBITER_NATIVE_SDK_BUILD, ORBITER_NATIVE_CPP_ABI,
    NativeFactory::initialize, NativeFactory::shutdown
};
}
extern "C" ORBITER_NATIVE_EXPORT const OrbiterNativeModuleDescriptor*
ORBITER_NATIVE_CALL OrbiterNativeQuery(std::uint32_t version) noexcept {
    return version==ORBITER_NATIVE_BOOTSTRAP_VERSION?&nativeModule:nullptr;
}
