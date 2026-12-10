#include "Player.h"
#include "Runtime.h"
#include "json.hpp"
#include "ModMenu/Settings.h"
#include "PassiveScreenRequest.h"
#include <fstream>
#include <iostream>
#include <stdexcept>
std::string Read(std::filesystem::path p){std::ifstream f(p);return {std::istreambuf_iterator<char>(f),{}};}
void Need(bool v){if(!v)throw std::runtime_error("Interop assertion failed");}
int main(int argc,char**argv){try{
    Need(argc==2);auto folder=std::filesystem::path(argv[1]);
    auto manifest=nlohmann::json::parse(Read(folder/"manifest.json"));
    auto version=manifest.at("version").get<std::string>();
    auto raw=Read(folder/"modmenu.settings.json");auto def=menu::ParseSettingsDescription(raw,"MuoniumPlayerBedrock","MuoniumPlayerBedrock.dll",version);Need(def.fields.size()==10&&def.hotReload);
    Need(def.version==5);unsigned bindings{};
    for(auto const& field:def.fields)if(field.type==menu::SettingType::Binding){
        ++bindings;Need(field.bindingModifiers==modmenu::binding::AllModifiers);
    }
    Need(bindings==10);
    for(auto const& field:def.fields)Need(field.type==menu::SettingType::Binding&&field.category==def.fields.front().category);
    auto config=mp::ParseConfig(Read(folder/"MuoniumPlayerBedrock.json"));Need(config.openKey=="NONE"&&config.playPauseKey=="NONE"&&config.nextKey=="NONE"&&config.previousKey=="NONE"&&config.speakerKey=="NONE"&&!config.speakerEnabled);
    auto fixture=std::filesystem::temp_directory_path()/(L"MuoniumMenuSettings-"+std::to_wstring(GetCurrentProcessId()));
    auto plugin=fixture/"MuoniumPlayerBedrock";Need(std::filesystem::create_directories(plugin));
    for(auto name:{"manifest.json","modmenu.settings.json"})std::filesystem::copy_file(folder/name,plugin/name);
    Need(mp::EnsurePlayerConfig(plugin));auto configPath=plugin/"MuoniumPlayerBedrock.json";
    auto seeded=nlohmann::json::parse(Read(configPath));seeded["hudEnabled"]=false;seeded["volume"]=37;seeded["lyricsMode"]=1;seeded["foreignSetting"]={{"keep",true}};
    {std::ofstream out(configPath);out<<seeded.dump(2);}
    auto original=Read(configPath);
    auto draft=menu::LoadSettings(fixture,"MuoniumPlayerBedrock");Need(draft.valid&&draft.hotReload&&draft.fields.size()==10);
    Need(Read(configPath)==original); // Unapplied changes / Cancel must not write.
    auto binding=modmenu::binding::Parse("CTRL+F6");Need(binding.has_value());
    for(auto& field:draft.fields){if(field.path=="/openKey")Need(menu::SetBinding(field,*binding));if(field.path=="/voiceMicrophoneKey")Need(menu::SetBinding(field,*modmenu::binding::Parse("CTRL+M")));if(field.path=="/voiceDeafenKey")Need(menu::SetBinding(field,*modmenu::binding::Parse("CTRL+D")));}
    auto saved=menu::ApplySettings(fixture,draft);Need(saved.saved);auto applied=mp::ParseConfig(Read(configPath));Need(!applied.hudEnabled&&applied.openKey=="CTRL+F6"&&applied.voiceMicrophoneKey=="CTRL+M"&&applied.voiceDeafenKey=="CTRL+D");
    auto after=nlohmann::json::parse(Read(configPath));auto before=seeded;
    for(auto const& field:def.fields){auto key=field.path.substr(1);after.erase(key);before.erase(key);}
    Need(after==before); // Apply may only change the ten bindings, never other settings.
    auto reopened=menu::LoadSettings(fixture,"MuoniumPlayerBedrock");Need(reopened.valid);for(auto& field:reopened.fields)if(field.path=="/openKey")Need(menu::SetBinding(field,{}));
    Need(menu::ApplySettings(fixture,reopened).saved&&mp::ParseConfig(Read(configPath)).openKey=="NONE");
    std::filesystem::remove_all(fixture);
    std::cout<<"Shortcut-only ModMenuBE page: ten bindings, one category, Apply/Cancel and all non-binding values preserved passed\n";return 0;
}catch(std::exception const&e){std::cerr<<e.what()<<"\n";return 1;}}
