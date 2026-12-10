#pragma once
#include "ModMenuD3D12Interop.h"

namespace mp::graphics_interop {
struct Binding {void* volatile* slot{};void* original{};};
struct Plan {
    std::array<Binding,5> bindings{};
    bool arke{},menu{};
    char const* arkeProfile{};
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
inline bool SystemOriginal(void* source,void* target,std::array<unsigned char,32> const& stock){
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
            if(NextJump(reinterpret_cast<void*>(at+n),next)&&next==entry+n)return true;
        }
        if(!NextJump(reinterpret_cast<void*>(at),at))return false;
    }
    return false;
}
inline bool Prepare(std::array<void*,5> const& targets,std::array<bool,5> const& pristine,Plan& result,std::string& reason){
    arke::Slots a;menu_d12::Slots m;std::string arkeReason,menuReason;
    bool hasArke=arke::Inspect(a,arkeReason),hasMenu=menu_d12::Inspect(m,menuReason);Plan plan;
    for(unsigned i=0;i<targets.size();i++){
        if(pristine[i])continue;
        int ai=i<2?int(i):i==4?2:-1,mi=i<4?int(i):-1;
        std::array<void*,2> callbacks{hasArke&&ai>=0?a.callbacks[ai]:nullptr,hasMenu&&mi>=0?m.callbacks[mi]:nullptr};
        std::array<void*,2> originals{callbacks[0]?a.originals[ai]:nullptr,callbacks[1]?m.originals[mi]:nullptr};
        std::array<void* volatile*,2> slots{callbacks[0]?a.addresses[ai]:nullptr,callbacks[1]?m.addresses[mi]:nullptr};
        std::array<unsigned char,32> stock{};
        if(!arke::OriginalSystemBytes(targets[i],stock)){reason="system-image";return false;}
        int owner=-1;
        for(int j=0;j<2;j++)if(callbacks[j]&&arke::DetourMatches(targets[i],callbacks[j],stock))owner=j;
        if(owner<0){reason="root-owner arke="+arkeReason+" modmenube="+menuReason;return false;}
        unsigned visited{};bool terminal=false;
        for(unsigned depth=0;depth<2;depth++){
            if(visited&(1u<<owner)){reason="owner-cycle";return false;}visited|=1u<<owner;
            plan.arke|=owner==0;plan.menu|=owner==1;
            auto other=1-owner;
            if(callbacks[other]&&JumpTo(originals[owner],callbacks[other])){owner=other;continue;}
            if(!SystemOriginal(originals[owner],targets[i],stock)){reason="original-chain";return false;}
            plan.bindings[i]={slots[owner],originals[owner]};terminal=true;break;
        }
        if(!terminal){reason="owner-cycle";return false;}
    }
    plan.arkeProfile=plan.arke?a.profile:nullptr;result=plan;return true;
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
