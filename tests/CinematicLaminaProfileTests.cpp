#include "Runtime.h"
#include "CinematicLaminaHooks.h"
#include <filesystem>
#include <fstream>
#include <iostream>
#include <stdexcept>

namespace {
unsigned checks{};
void need(bool value,char const* reason){++checks;if(!value)throw std::runtime_error(reason);}
struct Image {
    HMODULE value{};
    explicit Image(wchar_t const* path){
        // Owned test process: map the image without DllMain, TLS callbacks or
        // dependency resolution. None of its hook functions are ever invoked.
        value=LoadLibraryExW(path,nullptr,DONT_RESOLVE_DLL_REFERENCES);
        need(value!=nullptr,"Fixture image could not be mapped without execution");
    }
    ~Image(){if(value)FreeLibrary(value);}
};
struct PrefixMutation {
    unsigned char* at{};unsigned char before{};
    explicit PrefixMutation(std::uintptr_t address):at(reinterpret_cast<unsigned char*>(address)),before(*at){
        DWORD old{},unused{};
        need(VirtualProtect(at,1,PAGE_READWRITE,&old)!=0,"Owned mapped prefix must be writable for negative test");
        *at^=1;need(VirtualProtect(at,1,old,&unused)!=0,"Restore mapped image protection");
    }
    ~PrefixMutation(){DWORD old{},unused{};if(VirtualProtect(at,1,PAGE_READWRITE,&old)){*at=before;VirtualProtect(at,1,old,&unused);}}
};
}
int wmain(int argc,wchar_t** argv){try{
    need(argc==4,"Expected LeviLamina, PreLoader and Lamium fixture paths");
    mp::CinematicLaminaApi api;
    need(!mp::ResolveCinematicLaminaApi(api),"Absent official loader must refuse");
    Image loader(argv[1]),preloader(argv[2]);
    need(mp::ResolveCinematicLaminaApi(api)&&api.attach&&api.detach,"Exact official shared-hook API must resolve");
    need(!api.reviewedRenderOwner&&!api.reviewedSetupOwners[0]&&!api.reviewedSetupOwners[1],"Absent Lamium grants no occupied-entry permission");
    Image lamium(argv[3]);auto base=reinterpret_cast<std::uintptr_t>(lamium.value);
    auto lamiumBytes=std::filesystem::file_size(argv[3]);
    bool litematic=lamiumBytes==15018496,litematic2=lamiumBytes==15023104;
    bool newest=lamiumBytes==10649088;
    auto render=base+(litematic2?0x538f30:litematic?0x5383a0:newest?0x532f50:0x4b76e0);
    auto setup=base+(litematic2?0x30a20:litematic?0x309e0:newest?0x314f0:0x2f860);
    auto copy=base+(litematic2?0x2368e0:litematic?0x236870:newest?0x23ca30:0x20c6c0);
    need(mp::ResolveCinematicLaminaApi(api),"Lamium coexistence must retain the official API");
    // The live failing session independently resolves these exact two owners.
    need(api.reviewedRenderOwner==render,"Exact Lamium render owner must admit the verified chain");
    need(api.reviewedSetupOwners[0]==setup,"Exact Lamium free-camera owner must admit its reviewed registration");
    need(api.reviewedSetupOwners[1]==copy,"Exact Lamium camera-copy owner must admit the verified chain");
    auto setup0=api.reviewedSetupOwners[0],setup1=api.reviewedSetupOwners[1];
    {
        PrefixMutation mutation(setup);
        need(mp::ResolveCinematicLaminaApi(api)&&api.reviewedRenderOwner==render,"Free-camera mutation must preserve independently verified render owner");
        need(!api.reviewedSetupOwners[0]&&api.reviewedSetupOwners[1]==setup1,"Modified free-camera code must revoke only its occupied-entry permission");
    }
    {
        PrefixMutation mutation(render);
        need(mp::ResolveCinematicLaminaApi(api)&&!api.reviewedRenderOwner,"Modified render code must revoke occupied-entry permission");
        need(api.reviewedSetupOwners[0]==setup0&&api.reviewedSetupOwners[1]==setup1,"Render refusal must not invent or alter setup owners");
    }
    {
        PrefixMutation mutation(copy);
        need(mp::ResolveCinematicLaminaApi(api)&&api.reviewedRenderOwner==render,"Setup mutation must preserve independently verified render owner");
        need(!api.reviewedSetupOwners[1],"Modified camera-copy code must revoke occupied-entry permission");
    }
    need(mp::ResolveCinematicLaminaApi(api)&&api.reviewedRenderOwner==render&&api.reviewedSetupOwners[1]==setup1,"Restored exact image must resolve without stale negative cache");
    // Drop the real image before loading a byte-different DLL with the same
    // basename and identical target code; target prefixes alone are not trust.
    FreeLibrary(lamium.value);lamium.value=nullptr;
    auto unknownDir=std::filesystem::temp_directory_path()/(L"muonium-lamium-profile-"+std::to_wstring(GetCurrentProcessId()));
    struct Cleanup{std::filesystem::path path;~Cleanup(){std::error_code ec;std::filesystem::remove_all(path,ec);}}cleanup{unknownDir};
    need(std::filesystem::create_directory(unknownDir),"Create owned unknown-image fixture directory");
    auto unknown=unknownDir/L"Lamium.dll";
    std::filesystem::copy_file(argv[3],unknown);
    {std::fstream file(unknown,std::ios::in|std::ios::out|std::ios::binary);char byte{};
        file.seekg(0x40);file.read(&byte,1);byte^=1;file.seekp(0x40);file.write(&byte,1);
        need(bool(file),"Mutate only DOS stub in the owned file copy");}
    {Image changed(unknown.c_str());
        need(mp::ResolveCinematicLaminaApi(api)&&api.attach&&api.detach,"Unknown Lamium file must retain official API availability");
        need(!api.reviewedRenderOwner&&!api.reviewedSetupOwners[0]&&!api.reviewedSetupOwners[1],"Same target code with a different file identity must grant no occupied-entry permissions");}
    // Loader/preloader identity is independent of their export names. Neither
    // a copied DLL with an altered DOS stub nor an absent module may resolve.
    FreeLibrary(preloader.value);preloader.value=nullptr;
    need(!mp::ResolveCinematicLaminaApi(api)&&!api.attach&&!api.detach,"Absent PreLoader must revoke API");
    auto alteredLoader=unknownDir/L"LeviLamina.dll";
    auto alteredPreloader=unknownDir/L"PreLoader.dll";
    auto Alter=[&](std::filesystem::path const& original,std::filesystem::path const& changed){
        std::filesystem::copy_file(original,changed);
        std::fstream f(changed,std::ios::in|std::ios::out|std::ios::binary);char b{};
        f.seekg(0x40);f.read(&b,1);b^=1;f.seekp(0x40);f.write(&b,1);need(bool(f),"Alter owned library copy");
    };
    Alter(argv[2],alteredPreloader);
    {Image changed(alteredPreloader.c_str());need(!mp::ResolveCinematicLaminaApi(api)&&!api.attach,"Changed PreLoader identity must refuse");}
    Image restoredPreloader(argv[2]);
    FreeLibrary(loader.value);loader.value=nullptr;
    need(!mp::ResolveCinematicLaminaApi(api)&&!api.attach,"Absent LeviLamina must refuse");
    Alter(argv[1],alteredLoader);
    {Image changed(alteredLoader.c_str());need(!mp::ResolveCinematicLaminaApi(api)&&!api.attach,"Changed LeviLamina identity with unchanged exports must refuse");}
    std::cout<<"Exact Lamium image owners, loader identities and changed-prefix refusal: "<<checks<<" checks passed; foreign images never executed\n";
    return 0;
}catch(std::exception const& e){std::cerr<<e.what()<<'\n';return 1;}}
