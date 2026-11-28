// SPDX-License-Identifier: MIT
#pragma once
#include "orbitersdk.h"
#include "XRSoundEngine30.h"
#include "Production/NativeGraphics.h"
#include <fstream>
#include <dlfcn.h>
#include <link.h>
#include <map>
#include <string>
#include <algorithm>
#define NOLOOP 0
#define LOOP 1
enum EXTENDEDPLAY { DEFAULT, INTERNAL_ONLY, BOTHVIEW_FADED_CLOSE, BOTHVIEW_FADED_MEDIUM, BOTHVIEW_FADED_FAR, EXTERNAL_ONLY_FADED_CLOSE, EXTERNAL_ONLY_FADED_MEDIUM, EXTERNAL_ONLY_FADED_FAR, RADIO_SOUND };
#define PLAYCOUNTDOWNWHENTAKEOFF		1	// The countdown when you take-off
#define PLAYWHENATTITUDEMODECHANGE		3	// Play "rotation" "linear" sound 
#define PLAYGPWS						4	// The GPWS sound
#define PLAYMAINTHRUST					5	// Main thrust sound
#define PLAYHOVERTHRUST					6	// The hover thrust sound
#define PLAYATTITUDETHRUST				7	// The attitude thrust sound
#define PLAYDOCKINGSOUND				8	// The docking sound and radio
#define PLAYRADARBIP					9	// The radar 'bip' when near another vessel
#define PLAYWINDAIRSPEED				10	// The wind airspeed when atmosphere
#define PLAYDOCKLANDCLEARANCE			11	// The landing clearance sound.
#define PLAYLANDINGANDGROUNDSOUND		12	// Rolling, landing, speedbrake, crash sound
#define PLAYCABINAIRCONDITIONING		13	// Play the air conditionning sound
#define PLAYCABINRANDOMAMBIANCE			14	// Play the random pump and rumble sound
#define PLAYWINDAMBIANCEWHENLANDED		15	// Play the wind sound when landed
#define PLAYRADIOATC					16	// Play the atc radio sound 
#define DISPLAYTIMER					17	// Display the timer text at the bottom of the screen
#define PLAYRETROTHRUST					21	// --- NEW OrbiterSound 4.0 
#define PLAYUSERTHRUST					22	// --- NEW OrbiterSound 4.0, the aux or user group thrust. (eg: atlantis SRB)
#define PLAYWINDCOCKPITOPEN				23	// --- NEW OrbiterSound 4.0 if TRUE play planet wind and base sound even in internal view.
#define PLAYREENTRYAIRSPEED				24	// --- NEW OrbiterSound 4.0 the reentry sound, see demo scenario "reentry sound"

inline bool SoundOptionOnOff(int,int,BOOL);
namespace native_sound {
inline std::map<int,OBJHANDLE> vessels;
inline std::map<int,std::map<int,std::pair<std::string,XRSound::PlaybackType>>> waves;
inline std::map<int,std::map<int,BOOL>> options;
inline std::map<int,int> radio;
inline std::map<int,std::map<int,unsigned>> sampleRates;
inline unsigned sampleRate(const std::string& path) {
    const auto* files=orbiter::production::GetNativeRenderContext().programFiles;
    if(!files || !files->Contains(path))return 0;
    std::ifstream in(files->Resolve(path),std::ios::binary);
    char header[12];if(!in.read(header,12) || std::memcmp(header,"RIFF",4) || std::memcmp(header+8,"WAVE",4))return 0;
    auto word=[](const unsigned char* bytes) {return unsigned(bytes[0])|(unsigned(bytes[1])<<8)|(unsigned(bytes[2])<<16)|(unsigned(bytes[3])<<24);};
    unsigned char chunk[8];
    while(in.read(reinterpret_cast<char*>(chunk),8)) {
        unsigned size=word(chunk+4);
        if(!std::memcmp(chunk,"fmt ",4) && size>=16) {
            unsigned char format[8];if(!in.read(reinterpret_cast<char*>(format),8))return 0;
            return word(format+4);
        }
        in.seekg(std::streamoff(size)+(size&1),std::ios::cur);
    }
    return 0;
}
inline void* findPlugin();

inline std::map<int,XRSoundEngine30*> engines;
inline int nextId=1;
inline XRSoundEngine30* get(int id) {
    auto vessel=vessels.find(id);if(vessel==vessels.end())return nullptr;
    void* handle=findPlugin();
    using Factory=XRSoundEngine30*(*)(OBJHANDLE);
    auto factory=handle?reinterpret_cast<Factory>(dlsym(handle,"GetXRSoundEngineInstance")):nullptr;
    auto* engine=factory?factory(vessel->second):nullptr;
    if(handle)dlclose(handle);
    // A dock callback can arrive during world teardown after XRSound has
    // destroyed its per-vessel engines. Ask the live provider on every use.
    if (!engine) {
        engines.erase(id);
        return nullptr;
    }
    auto known = engines.find(id);
    if (known != engines.end() && known->second == engine) return engine;
    if (engine->GetVersion() < 3) return nullptr;
    engines[id]=engine;
    for(const auto& wave:waves[id])engine->LoadWav(wave.first,wave.second.first.c_str(),wave.second.second);
    for(const auto& option:options[id])SoundOptionOnOff(id,option.first,option.second);
    oapiWriteLog(const_cast<char*>("[SpaceX native] Connected queued add-on audio to XRSound"));
    return engine;
}
inline void release(OBJHANDLE vessel) {
    for(auto it=vessels.begin();it!=vessels.end();) {
        if(it->second==vessel) {int id=it->first;engines.erase(id);waves.erase(id);options.erase(id);radio.erase(id);sampleRates.erase(id);it=vessels.erase(it);}
        else ++it;
    }
}
inline void* findPlugin() {
    // Keep only the path across calls. The host owns the plugin's lifetime.
    static std::string lastPath;
    if (!lastPath.empty()) {
        if (void *live = dlopen(lastPath.c_str(), RTLD_NOW | RTLD_NOLOAD)) return live;
        lastPath.clear();
    }
    void* handle=nullptr;
    dl_iterate_phdr([](dl_phdr_info* info, size_t, void* result) {
        std::string path=info->dlpi_name;
        if(path.size()>=10 && path.substr(path.size()-10)=="XRSound.so") {
            *static_cast<void**>(result)=dlopen(path.c_str(),RTLD_NOW|RTLD_NOLOAD);
            if (*static_cast<void**>(result)) {
                lastPath = path;
                return 1;
            }
            return 0;
        }
        return 0;
    },&handle);
    return handle;
}
}
inline int ConnectToOrbiterSoundDLL(OBJHANDLE vessel) {
    const int id=native_sound::nextId++; native_sound::vessels[id]=vessel;
    // Native Orbiter initializes XRSound after vessel post-creation. Queue
    // requests until the first sound operation after plugin initialization.
    return id;
}
inline bool RequestLoadVesselWave(int id,int slot,const char* path,EXTENDEDPLAY type=DEFAULT) {
    if(!native_sound::vessels.count(id))return false;
    std::string file=path; std::replace(file.begin(),file.end(),'\\','/');
    using P=XRSound::PlaybackType;
    P play=type==INTERNAL_ONLY?P::InternalOnly:type==BOTHVIEW_FADED_CLOSE?P::BothViewClose:type==BOTHVIEW_FADED_MEDIUM?P::BothViewMedium:type==BOTHVIEW_FADED_FAR?P::BothViewFar:type==RADIO_SOUND?P::Radio:P::Global;
    if(type==EXTERNAL_ONLY_FADED_CLOSE || type==EXTERNAL_ONLY_FADED_MEDIUM || type==EXTERNAL_ONLY_FADED_FAR)return false;
    native_sound::waves[id][slot]={file,play};
    native_sound::sampleRates[id][slot]=native_sound::sampleRate(file);
    auto* e=native_sound::get(id);
    return !e || e->LoadWav(slot,file.c_str(),play);
}
inline bool PlayVesselWave(int id,int slot,int loop=NOLOOP,int volume=255,int frequency=0) {
    auto* e=native_sound::get(id); if(!e)return false;
    // OrbiterSound specifies an absolute playback frequency; XRSound uses a
    // ratio. Read the actual WAV rate (e.g. the AS350 sample is 32000 Hz).
    if(frequency) {
        const unsigned rate=native_sound::sampleRates[id][slot];
        if(rate)e->SetPlaybackSpeed(slot,float(frequency)/rate);
    } else e->SetPlaybackSpeed(slot,1.0f);
    const bool played=e->PlayWav(slot,loop!=0,std::clamp(volume/255.0f,0.0f,1.0f));
    if(!loop) {
        char message[128];std::snprintf(message,sizeof(message),"[SpaceX native] Custom sound %d: %s",slot,played?"playing":"unavailable");
        oapiWriteLog(message);
    }
    return played;
}
inline bool StopVesselWave(int id,int slot) {auto* e=native_sound::get(id); return e && e->StopWav(slot);}
inline bool PlayVesselRadioExclusiveWave(int id,int slot,int volume=255) {
    auto* e=native_sound::get(id); if(!e)return false;
    auto previous=native_sound::radio.find(id);
    if(previous!=native_sound::radio.end() && previous->second!=slot)e->StopWav(previous->second);
    native_sound::radio[id]=slot;
    return e->PlayWav(slot,false,std::clamp(volume/255.0f,0.0f,1.0f));
}
inline bool SoundOptionOnOff(int id,int option,BOOL enabled=TRUE) {
    if(!native_sound::vessels.count(id))return false;
    native_sound::options[id][option]=enabled;
    auto* e=native_sound::get(id); if(!e)return true;
    using S=XRSound;
    switch(option) {
    case PLAYMAINTHRUST:return e->SetDefaultSoundEnabled(S::MainEngines,enabled);
    case PLAYHOVERTHRUST:return e->SetDefaultSoundEnabled(S::HoverEngines,enabled);
    case PLAYATTITUDETHRUST:return e->SetDefaultSoundEnabled(S::RCSSustain,enabled);
    case PLAYCABINAIRCONDITIONING:return e->SetDefaultSoundEnabled(S::AirConditioning,enabled);
    case PLAYCABINRANDOMAMBIANCE:return e->SetDefaultSoundEnabled(S::CabinAmbienceGroup,enabled);
    case PLAYWINDAIRSPEED:return e->SetDefaultSoundEnabled(S::FlightWind,enabled);
    case PLAYRADARBIP:return e->SetDefaultSoundEnabled(S::DockingRadarBeep,enabled);
    case PLAYDOCKINGSOUND:
        e->SetDefaultSoundEnabled(S::DockingCallout,enabled);e->SetDefaultSoundEnabled(S::UndockingCallout,enabled);
        e->SetDefaultSoundEnabled(S::Undocking,enabled);return e->SetDefaultSoundEnabled(S::Docking,enabled);
    case PLAYDOCKLANDCLEARANCE:return e->SetDefaultSoundEnabled(S::YouAreClearedToLand,enabled);
    case PLAYWHENATTITUDEMODECHANGE:
        e->SetDefaultSoundEnabled(S::Rotation,enabled);return e->SetDefaultSoundEnabled(S::Translation,enabled);
    case PLAYGPWS:return e->SetDefaultSoundEnabled(S::AltitudeCalloutsGroup,enabled);
    case PLAYLANDINGANDGROUNDSOUND:
        e->SetDefaultSoundEnabled(S::TiresRolling,enabled);return e->SetDefaultSoundEnabled(S::Touchdown,enabled);
    // OrbiterSound-only UI/radio/countdown options have no XRSound counterpart.
    default:return false;
    }
}
inline bool SoundOptionOnOff3(int id,int option,BOOL enabled=TRUE) {return SoundOptionOnOff(id,option,enabled);}

#define REPLACE_MAIN_THRUST 10
inline bool ReplaceStockSound(int id,const char* file,int option) {
    return option==REPLACE_MAIN_THRUST && RequestLoadVesselWave(id,XRSound::MainEngines,file,BOTHVIEW_FADED_FAR);
}

inline bool IsPlaying(int id,int slot) {auto* e=native_sound::get(id);return e && e->IsWavPlaying(slot);}

#define SPACEX_NATIVE_SOUND 1
