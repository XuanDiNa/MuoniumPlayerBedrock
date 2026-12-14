// Reproduce the observed ModMenuBE -> Arke -> FPSUnlocker original-call chain.
// Real exact images are mapped without initialization; only typed test bodies run.
#define MP_THREE_OWNER_FIXTURE_ONLY
#include "D3D12CombinedInteropTests.cpp"
static std::array<void* volatile*,4> fpsSlots{};
static unsigned fpsPresents{},fpsResizes{};
static HRESULT WINAPI FpsPresent(IDXGISwapChain* s,UINT n,UINT flags){
    ++fpsPresents;return reinterpret_cast<HRESULT(WINAPI*)(IDXGISwapChain*,UINT,UINT)>(*fpsSlots[0])(s,n,flags);
}
static HRESULT WINAPI FpsPresent1(IDXGISwapChain1* s,UINT n,UINT flags,DXGI_PRESENT_PARAMETERS const* p){
    ++fpsPresents;return reinterpret_cast<HRESULT(WINAPI*)(IDXGISwapChain1*,UINT,UINT,DXGI_PRESENT_PARAMETERS const*)>(*fpsSlots[1])(s,n,flags,p);
}
static HRESULT WINAPI FpsResize(IDXGISwapChain* s,UINT n,UINT w,UINT h,DXGI_FORMAT fmt,UINT flags){
    ++fpsResizes;return reinterpret_cast<HRESULT(WINAPI*)(IDXGISwapChain*,UINT,UINT,UINT,DXGI_FORMAT,UINT)>(*fpsSlots[2])(s,n,w,h,fmt,flags);
}
static HRESULT WINAPI FpsResize1(IDXGISwapChain3* s,UINT n,UINT w,UINT h,DXGI_FORMAT fmt,UINT flags,UINT const* masks,IUnknown* const* queues){
    ++fpsResizes;return reinterpret_cast<HRESULT(WINAPI*)(IDXGISwapChain3*,UINT,UINT,UINT,DXGI_FORMAT,UINT,UINT const*,IUnknown* const*)>(*fpsSlots[3])(s,n,w,h,fmt,flags,masks,queues);
}
int main(int argc,char** argv){try{
    Require(argc==4||argc==5,"Arke, ModMenuBE and FPSUnlocker images required");
    std::string mode=argc==5?argv[4]:"";
    auto map=[](char const* p){auto m=LoadLibraryExW(std::filesystem::path(p).c_str(),nullptr,DONT_RESOLVE_DLL_REFERENCES);Require(m!=nullptr,"no-init foreign fixture mapping");return reinterpret_cast<std::byte*>(m);};
    auto arke=map(argv[1]),menu=map(argv[2]),fps=map(argv[3]);
    Fixture f(true);activeFixture=&f;
    auto st=*reinterpret_cast<void***>(f.swap.Get()),qt=*reinterpret_cast<void***>(f.queue.Get());
    std::array<void*,5> targets{st[8],st[22],st[13],st[39],qt[10]},originals{};
    // Independent addresses from exact files and the live 26.60.14 session.
    std::array<std::size_t,3> ac{0x9ef90,0x9f080,0x9f170},as{0x21d00b0,0x21d00b8,0x21d00c0};
    auto menuFixture=ModMenuFixture(argv[2]);
    auto mc=menuFixture.callbacks,ms=menuFixture.originals;
    std::array<std::size_t,4> fc{0x3a80,0x4150,0x48f0,0x52b0},fs{0x104b0,0x10570,0x10960,0x10a20};
    std::array<void*,3> ab{};std::array<void*,4> mb{},fb{};
    for(unsigned i=0;i<3;i++){ab[i]=arke+ac[i];activeSlots[i]=reinterpret_cast<void* volatile*>(arke+as[i]);}
    for(unsigned i=0;i<4;i++){mb[i]=menu+mc[i];menuSlots[i]=reinterpret_cast<void* volatile*>(menu+ms[i]);fb[i]=fps+fc[i];fpsSlots[i]=reinterpret_cast<void* volatile*>(fps+fs[i]);}
    bool padded=mode.starts_with("--padded");
    bool reverse=mode=="--reverse"||mode=="--padded-reverse",middle=mode=="--fps-middle"||mode=="--padded-middle",fpsOnly=mode=="--fps-only"||mode=="--padded-fps-only";
    Require(MH_Initialize()==MH_OK,"fixture hook owner");
    for(unsigned i=0;i<5;i++){
        if(fpsOnly&&i==4)continue;
        auto root=i==4?ab[2]:reverse||fpsOnly?fb[i]:mb[i];
        Require(MH_CreateHook(targets[i],root,&originals[i])==MH_OK,"fixture root hook");
        Require(MH_EnableHook(targets[i])==MH_OK,"fixture root enable");
    }
    auto write=[](void* at,void const* bytes,std::size_t length){DWORD old{},ignored{};Require(VirtualProtect(at,length,PAGE_EXECUTE_READWRITE,&old)!=FALSE,"fixture patch page");std::memcpy(at,bytes,length);VirtualProtect(at,length,old,&ignored);FlushInstructionCache(GetCurrentProcess(),at,length);};
    // Exact live dxgi.dll prologue: mov rax,rsp; mov [rax+20h],r9d. LeviLamina's
    // hook replaces all seven bytes with E9 + CC CC, while MinHook leaves two
    // original bytes. Replay the observed padding only in this owned process.
    if(padded){
        constexpr unsigned char prologue[]{0x48,0x8b,0xc4,0x44,0x89,0x48,0x20};
        constexpr unsigned char padding[]{0xcc,0xcc};
        for(unsigned i=2;i<4;i++){
            Require(!std::memcmp(originals[i],prologue,sizeof prologue),"recorded seven-byte DXGI prologue");
            write(static_cast<std::byte*>(targets[i])+5,padding,sizeof padding);
        }
        if(mode=="--padded-bad-tail"){
            unsigned char bad=static_cast<unsigned char*>(targets[2])[7]^1;write(static_cast<std::byte*>(targets[2])+7,&bad,1);
        }else if(mode=="--padded-wrong-return"){
            auto jump=static_cast<unsigned char*>(originals[2])+7;Require(jump[0]==0xff&&jump[1]==0x25,"fixture terminal indirect jump");
            std::int32_t offset{};std::memcpy(&offset,jump+2,4);auto wrong=static_cast<std::byte*>(targets[2])+6;write(jump+6+offset,&wrong,sizeof wrong);
        }else if(mode=="--padded-bad-copy"){
            unsigned char bad=static_cast<unsigned char*>(originals[2])[6]^1;write(static_cast<std::byte*>(originals[2])+6,&bad,1);
        }else if(mode=="--padded-bad-fill"){
            unsigned char bad=0x90;write(static_cast<std::byte*>(targets[2])+5,&bad,1);
        }
    }
    for(unsigned i=0;i<2;i++){
        if(fpsOnly){Store(fpsSlots[i],originals[i]);}
        else if(reverse){Store(fpsSlots[i],Wrapper(mb[i]));Store(menuSlots[i],Wrapper(ab[i]));Store(activeSlots[i],originals[i]);}
        else if(middle){Store(menuSlots[i],Wrapper(fb[i]));Store(fpsSlots[i],Wrapper(ab[i]));Store(activeSlots[i],originals[i]);}
        else{Store(menuSlots[i],Wrapper(Wrapper(ab[i])));Store(activeSlots[i],fb[i]);Store(fpsSlots[i],originals[i]);}
    }
    for(unsigned i=2;i<4;i++){
        if(fpsOnly){Store(fpsSlots[i],originals[i]);}
        else if(reverse){Store(fpsSlots[i],Wrapper(mb[i]));Store(menuSlots[i],originals[i]);}
        else{Store(menuSlots[i],Wrapper(fb[i]));Store(fpsSlots[i],originals[i]);}
    }
    if(!fpsOnly)Store(activeSlots[2],Wrapper(originals[4]));
    if(mode=="--unknown-tail")Store(fpsSlots[0],reinterpret_cast<void*>(UnknownPresent));
    if(mode=="--slot-empty")Store(fpsSlots[0],nullptr);
    if(mode=="--cycle")Store(fpsSlots[0],Wrapper(mb[0]));
    if(mode=="--callback-mutated"||mode=="--helper-mutated"){
        auto p=mode=="--helper-mutated"?fps+0x3fc0:static_cast<std::byte*>(fb[0]);DWORD old{},ignored{};
        Require(VirtualProtect(p,1,PAGE_EXECUTE_READWRITE,&old)!=FALSE,"fixture mutable page");*p^=std::byte{1};VirtualProtect(p,1,old,&ignored);
    }
    std::array<void*,11> before{};for(unsigned i=0;i<3;i++)before[i]=*activeSlots[i];for(unsigned i=0;i<4;i++){before[i+3]=*menuSlots[i];before[i+7]=*fpsSlots[i];}
    bool menuHidden=mode=="--menu-hidden";
    bool accept=mode.empty()||mode=="--padded"||reverse||middle||fpsOnly||menuHidden;
    auto prefix=L"Local\\MuoniumBedrock-0123456789abcdef0123456789abcdd3";
    Require(mp::OpenCompositionBridge(prefix,{},f.window,false),"private bridge");mp::EnableCompositionBridge(true,0);
    bool armed=false,paddingProven=false;for(auto const& s:messages){std::cout<<s<<'\n';armed|=s.find("D3D12 ARMED")!=std::string::npos;paddingProven|=s.find("paddingProofs=2")!=std::string::npos;}
    Require(armed==accept,"three verified owners admit; altered owners refuse");
    if(padded&&accept)Require(paddingProven,"both padded resize entries require terminal-copy proof");
    if(!accept){
        for(unsigned i=0;i<3;i++)Require(*activeSlots[i]==before[i],"refusal preserves Arke");
        for(unsigned i=0;i<4;i++){Require(*menuSlots[i]==before[i+3],"refusal preserves menu");Require(*fpsSlots[i]==before[i+7],"refusal preserves FPS");}
    }else{
        std::array<void*,3> at{reinterpret_cast<void*>(ForeignPresent),reinterpret_cast<void*>(ForeignPresent1),reinterpret_cast<void*>(ForeignExecute)};
        std::array<void*,4> mt{reinterpret_cast<void*>(MenuPresent),reinterpret_cast<void*>(MenuPresent1),reinterpret_cast<void*>(MenuResize),reinterpret_cast<void*>(MenuResize1)};
        std::array<void*,4> ft{reinterpret_cast<void*>(FpsPresent),reinterpret_cast<void*>(FpsPresent1),reinterpret_cast<void*>(FpsResize),reinterpret_cast<void*>(FpsResize1)};
        for(unsigned i=0;i<3;i++)ReplaceFixtureBody(ab[i],at[i]);for(unsigned i=0;i<4;i++){ReplaceFixtureBody(mb[i],mt[i]);ReplaceFixtureBody(fb[i],ft[i]);}
        auto mapping=OpenFileMappingW(FILE_MAP_ALL_ACCESS,FALSE,(std::wstring(prefix)+L"-composition").c_str());Require(mapping!=nullptr,"mailbox");
        auto shared=static_cast<std::byte*>(MapViewOfFile(mapping,FILE_MAP_ALL_ACCESS,0,0,mp::CompositionBytes));Require(shared!=nullptr,"shared pixels");
        auto publish=[&](bool probe,unsigned seq){mp::CompositionHeader h;h.sequence=seq;h.at=GetTickCount64();h.active=true;h.viewportWidth=f.width;h.viewportHeight=f.height;h.x=4;h.y=8;h.width=h.height=16;h.reserved=probe?mp::CompositionProbeOnly:0;std::memcpy(shared,&h,sizeof h);for(unsigned i=0;i<256;i++)reinterpret_cast<unsigned*>(shared+4096)[i]=0x80800000;InterlockedExchange(reinterpret_cast<LONG*>(shared+3076),1);};
        for(unsigned i=0;i<8;i++){publish(true,i+1);f.draw();}
        Require(*reinterpret_cast<LONG*>(shared+3072)==1,"backbuffer queue acknowledged");
        if(menuHidden){
            // A menu can hide the last visible lyric for longer than the Java
            // native-route lease. Empty intentional frames must keep that
            // lease alive without replaying the cached lyric pixels.
            for(unsigned i=0;i<16;i++){
                mp::CompositionHeader h;h.sequence=100+i;h.at=GetTickCount64();h.active=true;
                h.viewportWidth=f.width;h.viewportHeight=f.height;
                std::memcpy(shared,&h,sizeof h);InterlockedExchange(reinterpret_cast<LONG*>(shared+3076),1);
                auto index=f.swap->GetCurrentBackBufferIndex();f.draw();auto pixels=ReadPixels(f,index);
                auto p0=pixels.data()+(10*f.width+10)*4;
                Require(p0[0]==0&&p0[1]==255&&p0[2]==0,"hidden lyrics must not replay cached overlay pixels");
                Require(*reinterpret_cast<ULONGLONG*>(shared+3080)>=h.at,"intentional empty frame maintains native acknowledgement");
                Sleep(75);
            }
        }
        for(unsigned i=0;i<12;i++){
            f.present1=i%2;publish(false,i+9);auto index=f.swap->GetCurrentBackBufferIndex(),a=foreignPresents,m=menuPresents,p=fpsPresents;f.draw();
            auto pixels=ReadPixels(f,index);auto p0=pixels.data()+(10*f.width+10)*4;
            Require(p0[0]>=127&&p0[0]<=129&&(fpsOnly?p0[1]==0&&p0[2]>=126&&p0[2]<=128:p0[1]>=126&&p0[1]<=128&&p0[2]==0),"one blend after foreign drawing");
            Require((fpsOnly||foreignPresents==a+1&&menuPresents==m+1)&&fpsPresents==p+1,"each present owner forwarded once");
        }
        f.resize(256,160);Require(fpsResizes==1&&(fpsOnly||menuResizes==1),"each resize owner preserved");
        for(unsigned i=0;i<8;i++){publish(i<3,30+i);f.draw();}
        f.wait();for(auto& buffer:f.buffers)buffer.Reset();
        std::vector<UINT> masks(f.bufferCount,1);std::vector<IUnknown*> queues(f.bufferCount,f.queue.Get());
        Check(f.swap->ResizeBuffers1(f.bufferCount,288,176,DXGI_FORMAT_UNKNOWN,0,masks.data(),queues.data()),"three-owner ResizeBuffers1");
        f.width=288;f.height=176;f.targets();Require(fpsResizes==2&&(fpsOnly||menuResizes==2),"ResizeBuffers1 owners preserved");
        for(unsigned i=0;i<8;i++){publish(i<3,40+i);f.draw();}
        mp::CloseCompositionBridge();UnmapViewOfFile(shared);CloseHandle(mapping);
    }
    mp::CloseCompositionBridge();for(auto p:targets){MH_DisableHook(p);MH_RemoveHook(p);}
    std::cout<<"D3D12_THREE_OWNER foreignCodeExecuted=false mode="<<mode<<" passed\n";return 0;
}catch(std::exception const& e){std::cerr<<"FAIL "<<e.what()<<'\n';return 1;}}
