#include <Windows.h>
#include <filesystem>
#include <iostream>
#include <stdexcept>
#include "WorkspaceHandoff.h"
#include "Jobs.h"
namespace {
unsigned settingsOpens{},lastAction{};
LRESULT CALLBACK WindowProc(HWND h,UINT m,WPARAM w,LPARAM l){if(m==mp::OpenPlayerMessage){lastAction=unsigned(w);++settingsOpens;return 0;}return DefWindowProcW(h,m,w,l);}
void Need(bool v,char const* s){if(!v)throw std::runtime_error(s);}
template<class F>F Sym(HMODULE h,char const* n){auto p=GetProcAddress(h,n);Need(p!=nullptr,n);return reinterpret_cast<F>(p);}
void Pump(unsigned ms){auto end=GetTickCount64()+ms;do{MSG m{};while(PeekMessageW(&m,nullptr,0,0,PM_REMOVE)){TranslateMessage(&m);DispatchMessageW(&m);}Sleep(5);}while(GetTickCount64()<end);}
}
int wmain(int argc,wchar_t** argv){try{
    Need(argc>=3&&argc<=5,"mods folder and source required");auto mods=std::filesystem::path(argv[1]),root=std::filesystem::path(argv[2]);
    auto folder=mods/"MuoniumPlayerBedrock";for(auto n:{"manifest.json","modmenu.settings.json","modmenu.json"}){
        if(std::filesystem::exists(root/n))std::filesystem::copy_file(root/n,folder/n,std::filesystem::copy_options::overwrite_existing);
    }
    std::filesystem::create_directories(folder/"interface");std::filesystem::copy_file(root/"modmenu.settings.json",folder/"interface/modmenu.settings.json",std::filesystem::copy_options::overwrite_existing);
    auto owner=LoadLibraryW((folder/"MuoniumPlayerBedrock.dll").c_str());Need(owner!=nullptr,"provider DLL");
    auto start=Sym<void(*)(HWND,wchar_t const*)>(owner,"OwnerStart");auto stop=Sym<void(*)()>(owner,"OwnerStop");
    WNDCLASSW wc{};wc.lpfnWndProc=WindowProc;wc.hInstance=GetModuleHandleW(nullptr);wc.lpszClassName=L"OwnedOriginalSettingsFixture";RegisterClassW(&wc);
    auto window=CreateWindowW(wc.lpszClassName,L"",0,0,0,0,0,HWND_MESSAGE,nullptr,wc.hInstance,nullptr);Need(window!=nullptr,"owned settings request window");
    bool late=argc==5;
    if(late){start(window,folder.c_str());Pump(150);}
    auto menu=LoadLibraryW((mods/"ModMenuBE/ModMenuBE.dll").c_str());Need(menu!=nullptr,"local4 fixture");
    int mode=argc>=4?std::stoi(argv[3]):0;auto setMode=Sym<void(*)(int)>(menu,"WorkspaceMode");setMode(mode);
    if(!late)start(window,folder.c_str());Pump(250);
    if(mode){Need(!Sym<uint64_t(*)()>(menu,"WorkspaceSession")(),"unready/invalid workspace API must not register or fall back to local3");setMode(0);}
    Pump(350);
    Need(Sym<bool(*)()>(menu,"FixtureRegistered")(),"Configure must register original settings while retaining Workspace");
    Need(std::filesystem::exists(folder/"modmenu.settings.json"),"local4 must keep the root ordinary settings descriptor");
    Need(Sym<uint64_t(*)()>(menu,"WorkspaceSession")()!=0,"local4 provider must register through the real identity-checked API");
    auto state=Sym<mp::WorkspaceRequest(*)()>(owner,"OwnerState");auto phase=Sym<bool(*)(unsigned,unsigned)>(owner,"OwnerPhase");
    Need(state().request==0,"discovery cannot request Java or network work");
    Need(settingsOpens==0,"registration must not open settings");
    auto menuOpen=Sym<bool(*)()>(owner,"OwnerMenuOpen");
    Need(!menuOpen(),"closed ModMenu must not suppress world lyrics");
    Sym<void(*)(bool)>(menu,"FixtureMenuOpen")(true);Pump(150);
    Need(menuOpen(),"public ModMenu open state must reach the host without opening a player page");
    Need(settingsOpens==0&&state().request==0,"observing ModMenu must not start an action");
    Sym<void(*)(bool)>(menu,"FixtureMenuOpen")(false);Pump(150);
    Need(!menuOpen(),"closing ModMenu must restore passive rendering eligibility");
    Need(Sym<bool(*)()>(menu,"FixtureInvoke")(),"explicit original Configure action");
    Need(settingsOpens==0,"Configure callback only queues the request");Pump(200);
    Need(settingsOpens==1&&lastAction==12,"Configure asynchronously opens original settings exactly once");
    Pump(100);Need(settingsOpens==1,"passive polling cannot replay Configure");
    Sym<void(*)()>(owner,"OwnerSettings")();Pump(350);
    Need(!Sym<bool(*)()>(menu,"FixtureRegistered")(),"Shortcut settings must bypass external Configure while the passive page is open");
    Need(settingsOpens==1,"Opening shortcut settings cannot loop into original Configure");
    Need(Sym<int(*)()>(menu,"FixtureMenuVisible")()==1,"Shortcut settings must open the passive settings page");
    Need(menuOpen(),"passive shortcut settings must also suppress world lyrics");
    Need(std::filesystem::exists(folder/"modmenu.settings.json"),"Shortcut settings must keep the root descriptor");
    Sym<void(*)(bool)>(menu,"FixtureMenuOpen")(false);Pump(350);
    Need(Sym<bool(*)()>(menu,"FixtureRegistered")(),"Configure restores when shortcut settings closes");
    Need(Sym<bool(*)()>(menu,"FixtureInvoke")(),"Configure after shortcut settings");Pump(200);
    Need(settingsOpens==2&&lastAction==12,"Restored Configure returns to original settings");
    auto begin=Sym<uint64_t(*)(char const*)>(menu,"WorkspaceBegin");auto menuPhase=Sym<unsigned(*)()>(menu,"WorkspacePhase");
    auto finish=Sym<void(*)()>(menu,"WorkspaceFinish");
    Need(!begin("unknown"),"undeclared target refused");
    for(auto target:{"player","hud","presets","mini","island"}){
        auto request=begin(target);Need(request>(1ull<<63),"exact unsigned external request");Pump(150);
        auto r=state();Need(r.request==request&&r.phase==mp::WorkspacePhase::Requested,"explicit target delivery retains exact uint64 request");
        Need(menuPhase()==3,"delivery is not UI creation acknowledgement");Pump(100);Need(state().request==request,"polling cannot replay");
        Need(phase(1,2),"actual UI created");Pump(150);Need(state().phase==mp::WorkspacePhase::Accepted&&menuPhase()==4,"only actual UI creation activates handoff");
        Pump(150);Need(menuPhase()==4,"focus/page inactivity cannot implicitly return");
        Need(phase(4,5),"explicit Return button");Pump(150);Need(menuPhase()==5,"Return restores original workspace");finish();
    }
    auto failed=begin("player");Need(failed!=0,"failed target request");Pump(150);Need(phase(1,3),"target failed to create");Pump(150);Need(menuPhase()==6&&state().phase==mp::WorkspacePhase::Cancelled,"failed UI creation never acknowledges success");finish();
    auto cancelled=begin("player");Need(cancelled!=0,"cancelled scene request");Pump(150);Sym<void(*)()>(menu,"WorkspaceCancel")();
    Need(phase(1,2),"late created report");Pump(150);Need(state().phase==mp::WorkspacePhase::Cancelled,"cancelled menu rejects late creation");finish();
    Need(begin("player")!=0,"deadline request");Pump(150);Sym<void(*)()>(owner,"OwnerExpire")();Pump(150);
    Need(state().phase==mp::WorkspacePhase::Cancelled&&menuPhase()==6,"deadline cancels undelivered UI instead of replaying");finish();
    Sym<void(*)(bool)>(owner,"OwnerEnabled")(false);Pump(150);Need(begin("player")!=0,"disabled explicit menu request");Pump(150);Need(menuPhase()==6,"disabled provider refuses UI execution");finish();
    stop();Need(!Sym<uint64_t(*)()>(menu,"WorkspaceSession")(),"workspace shutdown unregisters");
    Need(!Sym<bool(*)()>(menu,"FixtureRegistered")(),"shutdown unregisters original settings callback");DestroyWindow(window);
    std::cout<<"Original Configure and identity-checked workspace passed\n";return 0;
}catch(std::exception const&e){std::cerr<<e.what()<<'\n';return 1;}}
