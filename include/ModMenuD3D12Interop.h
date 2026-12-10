#pragma once
#include "ArkeInterop.h"

namespace mp::menu_d12 {
// Exact installed ModMenuBE image, matched to its PDB through DIA loadDataForExe.
// See docs/D3D12-MODMENUBE-INTEROP.md. These call slots run
// after ModMenu's draw and resource release; no foreign instruction is changed.
inline constexpr char ImageHash[]="BB7CBE2C75AF8C63434B86D4D527A4FAD932CB50643D295159418015B935F7EC";
inline constexpr std::array<std::size_t,4> Callbacks{0xB8D40,0xB8DD0,0xB8E70,0xB8F50};
inline constexpr std::array<std::size_t,4> CallbackSizes{128,144,212,589};
inline constexpr std::array<std::size_t,4> OriginalSlots{0x20DB18,0x20DB20,0x20DB28,0x20DB30};
struct Slots {
    std::array<void* volatile*,4> addresses{};
    std::array<void*,4> originals{};
    std::array<void*,4> callbacks{};
};
inline bool Inspect(Slots& result,std::string& reason){
    HMODULE module{};if(!GetModuleHandleExW(0,L"ModMenuBE.dll",&module)){reason="modmenube-not-loaded";return false;}
    struct ReleaseModule {HMODULE module;~ReleaseModule(){FreeLibrary(module);}} reference{module};
    wchar_t path[32768]{};if(!GetModuleFileNameW(module,path,32768)){reason="modmenube-path";return false;}
    std::vector<unsigned char> image;
    if(!arke::LoadImage(path,image)||!arke::HashMatches(image,ImageHash)){reason="modmenube-image-hash";return false;}
    Slots candidate;
    for(unsigned i=0;i<4;i++){
        auto callback=reinterpret_cast<std::byte*>(module)+Callbacks[i];std::array<unsigned char,640> live{};
        auto expected=arke::ImageBytes(image,Callbacks[i],CallbackSizes[i]);
        if(!expected||!arke::Read(callback,live.data(),CallbackSizes[i],true)||std::memcmp(live.data(),expected,CallbackSizes[i])){reason="modmenube-callback-body";return false;}
        auto slot=reinterpret_cast<void* volatile*>(reinterpret_cast<std::byte*>(module)+OriginalSlots[i]);MEMORY_BASIC_INFORMATION memory{};
        if(!VirtualQuery(const_cast<void**>(slot),&memory,sizeof memory)||memory.State!=MEM_COMMIT||memory.AllocationBase!=module||
           (memory.Protect!=PAGE_READWRITE&&memory.Protect!=PAGE_WRITECOPY)){reason="modmenube-slot-page";return false;}
        void* original{};unsigned char byte{};
        if(!arke::Read(const_cast<void**>(slot),&original,sizeof original)||!arke::Read(original,&byte,1,true)){reason="modmenube-original-unavailable";return false;}
        auto address=reinterpret_cast<std::uintptr_t>(original);
        for(unsigned j=0;j<4;j++){
            auto begin=reinterpret_cast<std::uintptr_t>(module)+Callbacks[j];
            if(address>=begin&&address<begin+CallbackSizes[j]){reason="modmenube-original-recursive";return false;}
        }
        candidate.addresses[i]=slot;candidate.originals[i]=original;candidate.callbacks[i]=callback;
    }
    HMODULE pinned{};
    if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_PIN,reinterpret_cast<LPCWSTR>(module),&pinned)||pinned!=module){reason="modmenube-lifetime";return false;}
    result=candidate;return true;
}
inline bool Prepare(std::array<void*,4> const& targets,Slots& result,std::string& reason){
    Slots candidate;if(!Inspect(candidate,reason))return false;
    for(unsigned i=0;i<4;i++){
        std::array<unsigned char,32> stock{};
        if(!arke::OriginalSystemBytes(targets[i],stock)||!arke::DetourMatches(targets[i],candidate.callbacks[i],stock)){reason="modmenube-detour-owner";return false;}
        for(auto target:targets)if(candidate.originals[i]==target){reason="modmenube-original-recursive";return false;}
    }
    result=candidate;return true;
}
inline bool Commit(Slots const& slots,std::array<void*,4> const& callbacks){
    for(unsigned i=0;i<4;i++){
        if(InterlockedCompareExchangePointer(slots.addresses[i],callbacks[i],slots.originals[i])!=slots.originals[i]){
            while(i){--i;InterlockedCompareExchangePointer(slots.addresses[i],slots.originals[i],callbacks[i]);}
            return false;
        }
    }return true;
}
}
