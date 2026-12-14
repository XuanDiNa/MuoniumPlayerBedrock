#pragma once
#include "ModMenuD3D12Interop.h"
#include "FpsUnlockerInterop.h"

namespace mp::graphics_interop {
struct Binding {void* volatile* slot{};void* original{};};
struct Plan {
    std::array<Binding,5> bindings{};
    bool arke{},menu{},fps{};
    unsigned paddingProofs{};
    char const* arkeProfile{};
    char const* menuProfile{};
};
inline bool NextJump(void const* source,std::uintptr_t& next){
    unsigned char bytes[6]{};if(!arke::Read(source,bytes,sizeof bytes,true))return false;
    auto at=reinterpret_cast<std::uintptr_t>(source);std::int32_t displacement{};
    if(bytes[0]==0xe9){std::memcpy(&displacement,bytes+1,4);next=at+5+displacement;return true;}
    if(bytes[0]!=0xff||bytes[1]!=0x25)return false;
    std::memcpy(&displacement,bytes+2,4);
    return arke::Read(reinterpret_cast<void*>(at+6+displacement),&next,sizeof next);
}
inline bool JumpTo(void const* source,void const* target){
    auto at=reinterpret_cast<std::uintptr_t>(source);std::array<std::uintptr_t,8> visited{};
    for(unsigned i=0;i<visited.size();i++){
        if(at==reinterpret_cast<std::uintptr_t>(target))return true;
        for(unsigned j=0;j<i;j++)if(at==visited[j])return false;
        visited[i]=at;if(!NextJump(reinterpret_cast<void*>(at),at))return false;
    }
    return false;
}
// Accept an original-call trampoline only when its stolen bytes are identical
// to the system image and its next jump returns immediately after those bytes.
// Optional E9/FF25 wrappers are bounded; arbitrary executable pointers refuse.
inline bool SystemOriginal(void* source,void* target,std::array<unsigned char,32> const& stock,std::size_t* copied=nullptr){
    if(copied)*copied=0;
    auto at=reinterpret_cast<std::uintptr_t>(source),entry=reinterpret_cast<std::uintptr_t>(target);
    std::array<std::uintptr_t,8> visited{};
    for(unsigned i=0;i<visited.size();i++){
        if(at==entry)return false;
        for(unsigned j=0;j<i;j++)if(at==visited[j])return false;
        visited[i]=at;std::array<unsigned char,32> code{};
        if(!arke::Read(reinterpret_cast<void*>(at),code.data(),code.size(),true))return false;
        for(unsigned n=5;n+6<=code.size();n++){
            if(std::memcmp(code.data(),stock.data(),n))break;
            std::uintptr_t next{};
            if(NextJump(reinterpret_cast<void*>(at+n),next)&&next==entry+n){if(copied)*copied=n;return true;}
        }
        if(!NextJump(reinterpret_cast<void*>(at),at))return false;
    }
    return false;
}
// LeviLamina's E9 hook pads the remainder of whole stolen instructions with
// INT3. Accept that form only after the terminal trampoline has proved every
// copied byte and its exact return address. Bytes beyond that range stay exact.
inline bool VerifiedRoot(void* target,void* callback,std::array<unsigned char,32> const& stock,std::size_t copied,bool& padded){
    padded=false;
    if(arke::DetourMatches(target,callback,stock))return true;
    if(copied<=5||copied+6>stock.size())return false;
    std::array<unsigned char,32> live{};
    if(!arke::Read(target,live.data(),live.size(),true)||live[0]!=0xe9)return false;
    for(std::size_t i=5;i<copied;i++)if(live[i]!=0xcc)return false;
    if(std::memcmp(live.data()+copied,stock.data()+copied,stock.size()-copied)||!JumpTo(target,callback))return false;
    padded=true;return true;
}
inline bool Prepare(std::array<void*,5> const& targets,std::array<bool,5> const& pristine,Plan& result,std::string& reason){
    arke::Slots a;menu_d12::Slots m;fps_unlocker::Slots f;std::string arkeReason,menuReason,fpsReason;
    bool hasArke=arke::Inspect(a,arkeReason),hasMenu=menu_d12::Inspect(m,menuReason),hasFps=fps_unlocker::Inspect(f,fpsReason);Plan plan;
    constexpr std::array<char const*,5> names{"Present","Present1","ResizeBuffers","ResizeBuffers1","ExecuteCommandLists"};
    for(unsigned i=0;i<targets.size();i++){
        if(pristine[i])continue;
        int ai=i<2?int(i):i==4?2:-1,mi=i<4?int(i):-1;
        std::array<void*,3> callbacks{hasArke&&ai>=0?a.callbacks[ai]:nullptr,hasMenu&&mi>=0?m.callbacks[mi]:nullptr,hasFps&&mi>=0?f.callbacks[mi]:nullptr};
        std::array<void*,3> originals{callbacks[0]?a.originals[ai]:nullptr,callbacks[1]?m.originals[mi]:nullptr,callbacks[2]?f.originals[mi]:nullptr};
        std::array<void* volatile*,3> slots{callbacks[0]?a.addresses[ai]:nullptr,callbacks[1]?m.addresses[mi]:nullptr,callbacks[2]?f.addresses[mi]:nullptr};
        std::array<unsigned char,32> stock{};
        if(!arke::OriginalSystemBytes(targets[i],stock)){reason="system-image";return false;}
        int owner=-1;
        // Root ownership is provisional until the terminal trampoline and the
        // untouched suffix have both passed validation below. Nothing is written.
        for(int j=0;j<3;j++)if(callbacks[j]&&JumpTo(targets[i],callbacks[j])){
            if(owner>=0){reason="ambiguous-root";return false;}owner=j;
        }
        if(owner<0){reason=std::string("root-owner api=")+names[i]+" arke="+arkeReason+" modmenube="+menuReason+" fpsunlocker="+fpsReason;return false;}
        int rootOwner=owner;
        unsigned visited{};bool terminal=false;
        for(unsigned depth=0;depth<3;depth++){
            if(visited&(1u<<owner)){reason="owner-cycle";return false;}visited|=1u<<owner;
            plan.arke|=owner==0;plan.menu|=owner==1;plan.fps|=owner==2;
            int next=-1;
            for(int other=0;other<3;other++)if(other!=owner&&callbacks[other]&&JumpTo(originals[owner],callbacks[other])){
                if(next>=0){reason="ambiguous-owner";return false;}next=other;
            }
            if(next>=0){owner=next;continue;}
            std::size_t copied{};
            if(!SystemOriginal(originals[owner],targets[i],stock,&copied)){reason=std::string("original-chain api=")+names[i]+" owner="+std::to_string(owner)+" fpsunlocker="+fpsReason;return false;}
            bool padded{};
            if(!VerifiedRoot(targets[i],callbacks[rootOwner],stock,copied,padded)){reason=std::string("root-bytes api=")+names[i];return false;}
            plan.paddingProofs+=padded;
            plan.bindings[i]={slots[owner],originals[owner]};terminal=true;break;
        }
        if(!terminal){reason="owner-cycle";return false;}
    }
    plan.arkeProfile=plan.arke?a.profile:nullptr;plan.menuProfile=plan.menu?m.profileHash:nullptr;result=plan;return true;
}
inline void Rollback(Plan const& plan,std::array<void*,5> const& callbacks,unsigned count){
    while(count){--count;auto const& undo=plan.bindings[count];if(undo.slot)InterlockedCompareExchangePointer(undo.slot,undo.original,callbacks[count]);}
}
inline bool Commit(Plan const& plan,std::array<void*,5> const& callbacks){
    for(unsigned i=0;i<plan.bindings.size();i++){
        auto const& b=plan.bindings[i];if(!b.slot)continue;
        if(InterlockedCompareExchangePointer(b.slot,callbacks[i],b.original)==b.original)continue;
        Rollback(plan,callbacks,i);
        return false;
    }
    return true;
}
}
