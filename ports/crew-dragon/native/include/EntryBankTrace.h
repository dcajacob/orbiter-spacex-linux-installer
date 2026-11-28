#pragma once

#include <cstdio>
#include <cstdlib>

// Read-only observation of targeted entry. The replay runner supplies a unique
// output path. Ordinary flights do not open a file or calculate a second bank.
inline void TraceEntryBank(const VECTOR3 &airAxis, const VECTOR3 &zeroBankNormal, double command)
{
    static std::FILE *const output = []() -> std::FILE * {
        const char *path = std::getenv("SPACEX_ENTRY_BANK_TRACE");
        if (!path || !*path) return nullptr;
        auto *file = std::fopen(path, "w");
        if (file) std::fputs("time_s,command_deg,actual_deg\n", file);
        else std::perror(path);
        return file;
    }();
    if (!output) return;

    // The capsule lift plane contains its local +Z axis and the airflow.
    const VECTOR3 liftNormal = crossp(airAxis, _V(0, 0, 1));
    const double actual = std::atan2(dotp(airAxis, crossp(zeroBankNormal, liftNormal)),
                                     dotp(zeroBankNormal, liftNormal));
    std::fprintf(output, "%.9f,%.12f,%.12f\n", oapiGetSimTime(), command * DEG, actual * DEG);
}
