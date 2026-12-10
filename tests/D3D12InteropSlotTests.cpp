#include "D3D12Interop.h"
#include <iostream>
#include <stdexcept>

static void Require(bool value,char const* text){if(!value)throw std::runtime_error(text);}
int main(){try{
    int originals[5]{},replacement[5]{},foreign{};
    std::array<void*,5> values{},callbacks{};
    mp::graphics_interop::Plan plan;
    auto reset=[&]{for(unsigned i=0;i<5;i++){
        values[i]=&originals[i];callbacks[i]=&replacement[i];
        plan.bindings[i]={reinterpret_cast<void* volatile*>(&values[i]),values[i]};
    }};
    // A conflict at any position must roll back exactly the preceding writes.
    for(unsigned conflict=0;conflict<5;conflict++){
        reset();values[conflict]=&foreign;
        Require(!mp::graphics_interop::Commit(plan,callbacks),"changed slot refuses entire installation");
        for(unsigned i=0;i<5;i++)Require(values[i]==(i==conflict?static_cast<void*>(&foreign):&originals[i]),"partial commit leaves foreign owner and untouched slots intact");
    }
    reset();Require(mp::graphics_interop::Commit(plan,callbacks),"complete five-slot transaction");
    Require(values==callbacks,"five callbacks installed");
    values[1]=&foreign;
    mp::graphics_interop::Rollback(plan,callbacks,5);
    for(unsigned i=0;i<5;i++)Require(values[i]==(i==1?static_cast<void*>(&foreign):&originals[i]),"rollback preserves later foreign replacement");
    // Mixed ownership leaves pristine functions out of the slot transaction.
    reset();plan.bindings[2]={};plan.bindings[3]={};values[4]=&foreign;
    Require(!mp::graphics_interop::Commit(plan,callbacks),"sparse plan conflict");
    for(unsigned i=0;i<5;i++)Require(values[i]==(i==4?static_cast<void*>(&foreign):&originals[i]),"sparse rollback skips absent bindings");
    values[4]=&originals[4];Require(mp::graphics_interop::Commit(plan,callbacks),"sparse transaction success");
    Require(values[0]==callbacks[0]&&values[1]==callbacks[1]&&values[4]==callbacks[4]&&values[2]==&originals[2]&&values[3]==&originals[3],"only reviewed foreign slots change");
    mp::graphics_interop::Rollback(plan,callbacks,5);
    for(unsigned i=0;i<5;i++)Require(values[i]==&originals[i],"sparse rollback restores reviewed bindings");
    std::cout<<"D3D12_INTEROP_SLOTS conflictPositions=5 sparse=true conditionalRollback=true passed\n";return 0;
}catch(std::exception const& e){std::cerr<<"FAIL "<<e.what()<<'\n';return 1;}}
