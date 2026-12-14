#pragma once
#include "ArkeInterop.h"

namespace mp::fps_unlocker {
// Exact 1.0.0 binary and resident forwarding slots, checked against IDA and
// read-only live evidence in artifacts/log-audit-20261212. No foreign code is patched.
inline constexpr char ImageHash[]="1CE444340536813C859AE53ADF45584EA588BAD0B79F3AFF9E87468E8834F0EA";
inline constexpr std::array<std::size_t,4> Callbacks{0x3A80,0x4150,0x48F0,0x52B0};
inline constexpr std::array<std::size_t,4> CallbackSizes{105,120,208,252};
inline constexpr std::array<std::size_t,4> OriginalSlots{0x104B0,0x10570,0x10960,0x10A20};
struct Slots {
    std::array<void* volatile*,4> addresses{};
    std::array<void*,4> originals{},callbacks{};
};
inline bool Inspect(Slots& result,std::string& reason){
    HMODULE module{};if(!GetModuleHandleExW(0,L"FPSUnlocker.dll",&module)){reason="fpsunlocker-not-loaded";return false;}
    struct Reference {HMODULE module;~Reference(){FreeLibrary(module);}} reference{module};
    wchar_t path[32768]{};std::vector<unsigned char> image;
    if(!GetModuleFileNameW(module,path,32768)||!arke::LoadImage(path,image)||!arke::HashMatches(image,ImageHash)){reason="fpsunlocker-image-hash";return false;}
    // Present delegates to these helpers before invoking its original slot.
    constexpr std::array<std::size_t,6> offsets{0x3A80,0x4150,0x48F0,0x52B0,0x3FC0,0x4750};
    constexpr std::array<std::size_t,6> sizes{105,120,208,252,337,368};
    for(unsigned i=0;i<offsets.size();i++){
        std::array<unsigned char,368> live{};auto expected=arke::ImageBytes(image,offsets[i],sizes[i]);
        if(!expected||!arke::Read(reinterpret_cast<std::byte*>(module)+offsets[i],live.data(),sizes[i],true)||std::memcmp(live.data(),expected,sizes[i])){reason="fpsunlocker-callback-body";return false;}
    }
    Slots candidate;
    for(unsigned i=0;i<4;i++){
        auto slot=reinterpret_cast<void* volatile*>(reinterpret_cast<std::byte*>(module)+OriginalSlots[i]);MEMORY_BASIC_INFORMATION memory{};
        if(!VirtualQuery(const_cast<void**>(slot),&memory,sizeof memory)||memory.AllocationBase!=module||memory.State!=MEM_COMMIT||
           (memory.Protect!=PAGE_READWRITE&&memory.Protect!=PAGE_WRITECOPY)){reason="fpsunlocker-slot-page";return false;}
        void* original{};unsigned char byte{};
        if(!arke::Read(const_cast<void**>(slot),&original,sizeof original)||!arke::Read(original,&byte,1,true)){reason="fpsunlocker-original-unavailable";return false;}
        auto address=reinterpret_cast<std::uintptr_t>(original);
        for(unsigned j=0;j<offsets.size();j++){
            auto begin=reinterpret_cast<std::uintptr_t>(module)+offsets[j];
            if(address>=begin&&address<begin+sizes[j]){reason="fpsunlocker-original-recursive";return false;}
        }
        candidate.addresses[i]=slot;candidate.originals[i]=original;candidate.callbacks[i]=reinterpret_cast<std::byte*>(module)+Callbacks[i];
    }
    HMODULE pinned{};
    if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_PIN,reinterpret_cast<LPCWSTR>(module),&pinned)||pinned!=module){reason="fpsunlocker-lifetime";return false;}
    result=candidate;return true;
}
}
