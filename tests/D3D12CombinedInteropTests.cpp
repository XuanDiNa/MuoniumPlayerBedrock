// Exercise the observed Arke -> ModMenu chain and its opposite load order.
// Foreign images are mapped without initialization; only typed test bodies run.
#define MP_ARKE_FIXTURE_ONLY
#include "D3D12ArkeInteropTests.cpp"
#include <string_view>
#include "ModMenuInteropFixture.h"
static std::array<void* volatile*,4> menuSlots{};
static unsigned menuPresents{},menuResizes{};
static HRESULT WINAPI MenuPresent(IDXGISwapChain* s,UINT sync,UINT flags){
    ++menuPresents;PaintForeign();
    return reinterpret_cast<HRESULT(WINAPI*)(IDXGISwapChain*,UINT,UINT)>(*menuSlots[0])(s,sync,flags);
}
static HRESULT WINAPI MenuPresent1(IDXGISwapChain1* s,UINT sync,UINT flags,DXGI_PRESENT_PARAMETERS const* p){
    ++menuPresents;PaintForeign();
    return reinterpret_cast<HRESULT(WINAPI*)(IDXGISwapChain1*,UINT,UINT,DXGI_PRESENT_PARAMETERS const*)>(*menuSlots[1])(s,sync,flags,p);
}
static HRESULT WINAPI MenuResize(IDXGISwapChain* s,UINT n,UINT w,UINT h,DXGI_FORMAT fmt,UINT flags){
    ++menuResizes;return reinterpret_cast<HRESULT(WINAPI*)(IDXGISwapChain*,UINT,UINT,UINT,DXGI_FORMAT,UINT)>(*menuSlots[2])(s,n,w,h,fmt,flags);
}
static HRESULT WINAPI MenuResize1(IDXGISwapChain3* s,UINT n,UINT w,UINT h,DXGI_FORMAT fmt,UINT flags,UINT const* masks,IUnknown* const* queues){
    ++menuResizes;return reinterpret_cast<HRESULT(WINAPI*)(IDXGISwapChain3*,UINT,UINT,UINT,DXGI_FORMAT,UINT,UINT const*,IUnknown* const*)>(*menuSlots[3])(s,n,w,h,fmt,flags,masks,queues);
}
static void Store(void* volatile* slot,void* value){InterlockedExchangePointer(slot,value);}
static void* Wrapper(void* target){
    // Literal form observed in the loader's resident forwarding stubs.
    auto p=static_cast<unsigned char*>(VirtualAlloc(nullptr,64,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE));
    Require(p!=nullptr,"owned wrapper allocation");unsigned char bytes[]{0xff,0x25,2,0,0,0,0xcc,0xcc};
    std::memcpy(p,bytes,sizeof bytes);std::memcpy(p+8,&target,sizeof target);
    DWORD previous{};Require(VirtualProtect(p,64,PAGE_EXECUTE_READ,&previous)!=FALSE,"owned wrapper protection");
    return p;
}
#ifndef MP_THREE_OWNER_FIXTURE_ONLY
int main(int argc,char** argv){try{
    Require(argc>=3&&argc<=5,"exact current Arke and ModMenu images required");
    bool reverse=false,arkeOnly=false;std::string mode;
    for(int i=3;i<argc;i++){std::string v=argv[i];if(v=="--reverse")reverse=true;else if(v=="--arke-only")arkeOnly=true;else mode=v;}
    auto arke=LoadLibraryExW(std::filesystem::path(argv[1]).c_str(),nullptr,DONT_RESOLVE_DLL_REFERENCES);
    auto menu=arkeOnly?nullptr:LoadLibraryExW(std::filesystem::path(argv[2]).c_str(),nullptr,DONT_RESOLVE_DLL_REFERENCES);
    Require(arke&&(arkeOnly||menu),"no-init foreign images");
    Fixture f(true);activeFixture=&f;
    auto st=*reinterpret_cast<void***>(f.swap.Get()),qt=*reinterpret_cast<void***>(f.queue.Get());
    std::array<void*,5> targets{st[8],st[22],st[13],st[39],qt[10]},originals{};
    std::array<void*,3> arkeCallbacks{};std::array<void*,4> menuCallbacks{};
    // Fixture addresses are independent evidence, not production constants.
    bool arke19=std::filesystem::file_size(argv[1])==36677120;
    std::array<std::size_t,3> ac=arke19?std::array<std::size_t,3>{0x9ef90,0x9f080,0x9f170}:std::array<std::size_t,3>{0x96240,0x96330,0x96420};
    std::array<std::size_t,3> as=arke19?std::array<std::size_t,3>{0x21d00b0,0x21d00b8,0x21d00c0}:std::array<std::size_t,3>{0x21b11b0,0x21b11b8,0x21b11c0};
    auto menuFixture=ModMenuFixture(argv[2]);
    auto mc=menuFixture.callbacks,ms=menuFixture.originals;
    for(unsigned i=0;i<3;i++){arkeCallbacks[i]=reinterpret_cast<std::byte*>(arke)+ac[i];activeSlots[i]=reinterpret_cast<void* volatile*>(reinterpret_cast<std::byte*>(arke)+as[i]);}
    if(menu)for(unsigned i=0;i<4;i++){menuCallbacks[i]=reinterpret_cast<std::byte*>(menu)+mc[i];menuSlots[i]=reinterpret_cast<void* volatile*>(reinterpret_cast<std::byte*>(menu)+ms[i]);}
    Require(MH_Initialize()==MH_OK,"fixture hook owner");
    for(unsigned i=0;i<5;i++){
        if(arkeOnly&&(i==2||i==3))continue;
        auto callback=i==4?arkeCallbacks[2]:i>=2?menuCallbacks[i]:reverse?menuCallbacks[i]:arkeCallbacks[i];
        if(i==0&&mode=="--unknown-root")callback=reinterpret_cast<void*>(UnknownPresent);
        Require(MH_CreateHook(targets[i],callback,&originals[i])==MH_OK,"fixture root hook");
        Require(MH_EnableHook(targets[i])==MH_OK,"fixture root enable");
    }
    for(unsigned i=0;i<2;i++){
        if(arkeOnly)Store(activeSlots[i],originals[i]);
        else if(reverse){Store(activeSlots[i],originals[i]);Store(menuSlots[i],Wrapper(Wrapper(arkeCallbacks[i])));}
        else{Store(menuSlots[i],originals[i]);Store(activeSlots[i],Wrapper(Wrapper(menuCallbacks[i])));}
    }
    Store(activeSlots[2],Wrapper(Wrapper(originals[4])));
    if(menu){Store(menuSlots[2],originals[2]);Store(menuSlots[3],originals[3]);}
    auto leaf=arkeOnly||reverse?activeSlots[0]:menuSlots[0];
    auto outer=reverse?menuSlots[0]:activeSlots[0];
    if(mode=="--slot-empty")Store(leaf,nullptr);
    if(mode=="--slot-recursive")Store(leaf,targets[0]);
    if(mode=="--unknown-tail")Store(leaf,reinterpret_cast<void*>(UnknownPresent));
    if(mode=="--cycle")Store(leaf,Wrapper(reverse?menuCallbacks[0]:arkeCallbacks[0]));
    if(mode=="--unknown-middle")Store(outer,Wrapper(reinterpret_cast<void*>(UnknownPresent)));
    if(mode=="--callback-mutated"){
        auto p=static_cast<std::byte*>(arkeCallbacks[0]);DWORD protection{},unused{};
        Require(VirtualProtect(p,1,PAGE_EXECUTE_READWRITE,&protection)!=FALSE,"owned callback mutation");
        *p^=std::byte{1};VirtualProtect(p,1,protection,&unused);
    }
    std::array<void*,3> beforeArke{};std::array<void*,4> beforeMenu{};
    for(unsigned i=0;i<3;i++)beforeArke[i]=*activeSlots[i];
    if(menu)for(unsigned i=0;i<4;i++)beforeMenu[i]=*menuSlots[i];
    auto prefix=L"Local\\MuoniumBedrock-0123456789abcdef0123456789abcdd1";
    Require(mp::OpenCompositionBridge(prefix,{},f.window,false),"private composition bridge");mp::EnableCompositionBridge(true,0);
    bool armed=false;for(auto const& line:messages){std::cout<<line<<'\n';armed|=line.find("D3D12 ARMED")!=std::string::npos;}
    if(mode.empty())Require(armed,"reviewed combined chain must admit and preserve both owners");
    else Require(!armed,"unknown or changed chain must retain fallback");
    if(!mode.empty()){
        for(unsigned i=0;i<3;i++)Require(*activeSlots[i]==beforeArke[i],"refusal preserves every Arke slot");
        if(menu)for(unsigned i=0;i<4;i++)Require(*menuSlots[i]==beforeMenu[i],"refusal preserves every ModMenu slot");
    }else{
        for(unsigned i=0;i<2;i++){
            auto changed=arkeOnly||reverse?activeSlots[i]:menuSlots[i];
            auto untouched=reverse?menuSlots[i]:activeSlots[i];
            Require(*changed!=(arkeOnly||reverse?beforeArke[i]:beforeMenu[i]),"only terminal original slot receives composition");
            if(menu)Require(*untouched==(reverse?beforeMenu[i]:beforeArke[i]),"intermediate owner forwarding unchanged");
        }
        std::array<void*,3> arkeBodies{reinterpret_cast<void*>(ForeignPresent),reinterpret_cast<void*>(ForeignPresent1),reinterpret_cast<void*>(ForeignExecute)};
        std::array<void*,4> menuBodies{reinterpret_cast<void*>(MenuPresent),reinterpret_cast<void*>(MenuPresent1),reinterpret_cast<void*>(MenuResize),reinterpret_cast<void*>(MenuResize1)};
        for(unsigned i=0;i<3;i++)ReplaceFixtureBody(arkeCallbacks[i],arkeBodies[i]);
        if(menu)for(unsigned i=0;i<4;i++)ReplaceFixtureBody(menuCallbacks[i],menuBodies[i]);
        auto mapping=OpenFileMappingW(FILE_MAP_ALL_ACCESS,FALSE,(std::wstring(prefix)+L"-composition").c_str());Require(mapping!=nullptr,"owned mailbox");
        auto shared=static_cast<std::byte*>(MapViewOfFile(mapping,FILE_MAP_ALL_ACCESS,0,0,mp::CompositionBytes));Require(shared!=nullptr,"mailbox pixels");
        auto publish=[&](bool probe,unsigned seq){mp::CompositionHeader h;h.sequence=seq;h.at=GetTickCount64();h.active=true;h.viewportWidth=f.width;h.viewportHeight=f.height;h.x=4;h.y=8;h.width=h.height=16;h.reserved=probe?mp::CompositionProbeOnly:0;
            std::memcpy(shared,&h,sizeof h);for(unsigned i=0;i<256;i++)reinterpret_cast<unsigned*>(shared+4096)[i]=0x80800000;InterlockedExchange(reinterpret_cast<LONG*>(shared+3076),1);};
        for(unsigned i=0;i<8;i++){publish(true,i+1);f.draw();}
        Require(*reinterpret_cast<LONG*>(shared+3072)==1,"verified backbuffer queue through both owners");
        for(unsigned i=0;i<20;i++){
            f.present1=i%2;publish(false,9+i);auto index=f.swap->GetCurrentBackBufferIndex(),a=foreignPresents,m=menuPresents;f.draw();
            auto pixels=ReadPixels(f,index);auto p=pixels.data()+(10*f.width+10)*4;auto outside=pixels.data()+(2*f.width+2)*4;
            Require(p[0]>=127&&p[0]<=129&&p[1]>=126&&p[1]<=128&&p[2]==0,"single red player blend AFTER both green foreign overlays");
            Require(outside[0]==0&&outside[1]==255&&outside[2]==0,"foreign pixels outside player remain");
            Require(foreignPresents==a+1&&(arkeOnly||menuPresents==m+1),"each foreign present callback runs exactly once");
        }
        f.resize(256,160);Require(arkeOnly||menuResizes==1,"ModMenu resize still runs");
        for(unsigned i=0;i<8;i++){publish(i<3,40+i);f.draw();}
        f.wait();for(auto& b:f.buffers)b.Reset();std::vector<UINT> masks(f.bufferCount,1);std::vector<IUnknown*> queues(f.bufferCount,f.queue.Get());
        Check(f.swap->ResizeBuffers1(f.bufferCount,288,176,DXGI_FORMAT_UNKNOWN,0,masks.data(),queues.data()),"combined ResizeBuffers1");
        f.width=288;f.height=176;f.targets();Require(arkeOnly||menuResizes==2,"ModMenu ResizeBuffers1 still runs");
        for(unsigned i=0;i<8;i++){publish(i<3,48+i);f.draw();}
        Require(foreignExecutes>20,"Arke execution callback preserved");
        mp::CloseCompositionBridge();UnmapViewOfFile(shared);CloseHandle(mapping);
    }
    mp::CloseCompositionBridge();
    for(unsigned i=0;i<5;i++){if(arkeOnly&&(i==2||i==3))continue;
        Require(MH_DisableHook(targets[i])==MH_OK,"only fixture disables its root hook");Require(MH_RemoveHook(targets[i])==MH_OK,"only fixture removes root hook");}
    std::cout<<"D3D12_COMBINED foreignCodeExecuted=false reverse="<<reverse<<" arkeOnly="<<arkeOnly<<" mode="<<mode<<" passed\n";return 0;
}catch(std::exception const& e){std::cerr<<"FAIL "<<e.what()<<'\n';return 1;}}
#endif
