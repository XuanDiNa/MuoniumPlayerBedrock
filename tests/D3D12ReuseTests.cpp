// Real owned GPU readback: a repeated source frame uploads once, even when
// command allocators rotate or earlier reads of its texture are still pending.
#define MP_NATIVE_FIXTURE_ONLY
#include "D3D12NativeTests.cpp"
#undef MP_NATIVE_FIXTURE_ONLY
#include "D3D12Composition.h"
struct PendingPixel {
    ComPtr<ID3D12CommandAllocator> allocator;ComPtr<ID3D12GraphicsCommandList> list;ComPtr<ID3D12Resource> readback;
    D3D12_PLACED_SUBRESOURCE_FOOTPRINT footprint{};
    PendingPixel(Fixture& f){
        auto buffer=f.buffers[f.swap->GetCurrentBackBufferIndex()];auto desc=buffer->GetDesc();UINT64 bytes{};
        f.device->GetCopyableFootprints(&desc,0,1,0,&footprint,nullptr,nullptr,&bytes);
        D3D12_HEAP_PROPERTIES heap{};heap.Type=D3D12_HEAP_TYPE_READBACK;D3D12_RESOURCE_DESC rd{};
        rd.Dimension=D3D12_RESOURCE_DIMENSION_BUFFER;rd.Width=bytes;rd.Height=1;rd.DepthOrArraySize=rd.MipLevels=1;
        rd.SampleDesc.Count=1;rd.Layout=D3D12_TEXTURE_LAYOUT_ROW_MAJOR;
        Check(f.device->CreateCommittedResource(&heap,D3D12_HEAP_FLAG_NONE,&rd,D3D12_RESOURCE_STATE_COPY_DEST,nullptr,IID_PPV_ARGS(&readback)),"pending snapshot storage");
        Check(f.device->CreateCommandAllocator(D3D12_COMMAND_LIST_TYPE_DIRECT,IID_PPV_ARGS(&allocator)),"pending snapshot allocator");
        Check(f.device->CreateCommandList(0,D3D12_COMMAND_LIST_TYPE_DIRECT,allocator.Get(),nullptr,IID_PPV_ARGS(&list)),"pending snapshot list");
        D3D12_RESOURCE_BARRIER b{};b.Type=D3D12_RESOURCE_BARRIER_TYPE_TRANSITION;b.Transition.pResource=buffer.Get();
        b.Transition.Subresource=D3D12_RESOURCE_BARRIER_ALL_SUBRESOURCES;b.Transition.StateBefore=D3D12_RESOURCE_STATE_PRESENT;b.Transition.StateAfter=D3D12_RESOURCE_STATE_COPY_SOURCE;
        list->ResourceBarrier(1,&b);D3D12_TEXTURE_COPY_LOCATION src{},dst{};
        src.pResource=buffer.Get();src.Type=D3D12_TEXTURE_COPY_TYPE_SUBRESOURCE_INDEX;
        dst.pResource=readback.Get();dst.Type=D3D12_TEXTURE_COPY_TYPE_PLACED_FOOTPRINT;dst.PlacedFootprint=footprint;
        list->CopyTextureRegion(&dst,0,0,0,&src,nullptr);std::swap(b.Transition.StateBefore,b.Transition.StateAfter);list->ResourceBarrier(1,&b);
        Check(list->Close(),"pending snapshot close");ID3D12CommandList* lists[]{list.Get()};f.queue->ExecuteCommandLists(1,lists);
    }
    std::array<unsigned,3> pixel(){
        void* data{};D3D12_RANGE range{0,static_cast<SIZE_T>(footprint.Offset+21*footprint.Footprint.RowPitch)};
        Check(readback->Map(0,&range,&data),"pending snapshot map");
        auto p=static_cast<unsigned char*>(data)+footprint.Offset+20*footprint.Footprint.RowPitch+20*4;
        std::array<unsigned,3> result{p[0],p[1],p[2]};D3D12_RANGE none{};readback->Unmap(0,&none);return result;
    }
};
int main(int argc,char** argv){try{
    bool measure=false,triple=false,warp=false;
    for(int i=1;i<argc;i++){measure|=std::string(argv[i])=="--measure";triple|=std::string(argv[i])=="--triple";warp|=std::string(argv[i])=="--warp";}
    Fixture f(warp,triple?3:2);mp::D3D12Composition gpu;
    auto frame=[&](UINT64 seq,UINT w,UINT h,unsigned color){
        mp::CompositionFrame v;v.header.sequence=seq;v.header.at=GetTickCount64();v.header.active=1;
        v.header.viewportWidth=f.width;v.header.viewportHeight=f.height;v.header.width=w;v.header.height=h;
        v.screen.resize(SIZE_T(w)*h*4);for(unsigned k=0;k<w*h;k++)reinterpret_cast<unsigned*>(v.screen.data())[k]=color;
        return v;
    };
    UINT64 expectedBytes{};
    for(unsigned n=0;n<12;n++){
        auto v=frame(n+1,128,64,n%2?0x80008000:0x80800000);expectedBytes+=v.screen.size();
        for(unsigned repeat=0;repeat<6;repeat++){
            auto index=f.swap->GetCurrentBackBufferIndex();f.submit();f.wait();v.header.at=GetTickCount64();
            Require(gpu.present(f.swap.Get(),f.queue.Get(),v,GetTickCount64())==mp::D3D12Draw::Drawn,"repeated source remains visible");
            f.present();auto pixels=ReadPixels(f,index);auto p=pixels.data()+(20*f.width+20)*4;
            Require(n%2?p[0]==0&&p[1]>=127&&p[1]<=129:p[0]>=127&&p[0]<=129&&p[1]==0,"reused frame changes color only when source changes");
            Require(p[2]>=126&&p[2]<=128,"repeated source is blended exactly once per game frame");
        }
    }
    auto repeated=gpu.transferStats();
    std::cout<<"REUSE_REPEAT buffers="<<f.bufferCount<<" sourceFrames=12 presents=72 expectedBytes="<<expectedBytes<<" actualBytes="<<repeated.uploadBytes<<" allocations="<<repeated.allocations<<std::endl;
    if(!measure)Require(repeated.uploadBytes==expectedBytes,"each source frame must upload exactly once across rotating command slots");
    auto allocations=repeated.allocations;
    for(unsigned n=0;n<32;n++){
        bool large=n%16<8;auto v=frame(100+n,large?f.width:1,large?f.height:1,0x80008000);
        auto index=f.swap->GetCurrentBackBufferIndex();f.submit();f.wait();
        Require(gpu.present(f.swap.Get(),f.queue.Get(),v,GetTickCount64())==mp::D3D12Draw::Drawn,"alternating full and tiny crops draw");
        f.present();auto pixels=ReadPixels(f,index);auto edge=pixels.data()+((f.height-1)*f.width+f.width-1)*4;
        Require(large?edge[1]>=127&&edge[1]<=129:edge[1]==0,"no old pixels escape a smaller crop");
    }
    auto alternating=gpu.transferStats();std::cout<<"REUSE_CAPACITY changes=32 allocations="<<alternating.allocations-allocations<<std::endl;
    if(!measure)Require(alternating.allocations-allocations<=2,"completed small and full textures should be reused without size thrashing");
    Require(gpu.reset(),"retire first phase resources");

    // Hold the GPU queue without sleeping: CPU submissions can rotate command
    // slots while the same immutable texture remains referenced by pending work.
    auto v=frame(300,128,64,0x80800000);f.submit();f.wait();
    Require(gpu.present(f.swap.Get(),f.queue.Get(),v,GetTickCount64())==mp::D3D12Draw::Drawn,"warm shared texture");f.wait();
    auto initial=gpu.transferStats();
    ComPtr<ID3D12Fence> blocked;Check(f.device->CreateFence(0,D3D12_FENCE_FLAG_NONE,IID_PPV_ARGS(&blocked)),"controlled GPU fence");
    struct Release {ID3D12Fence* f;~Release(){f->Signal(1);}} release{blocked.Get()};
    Check(f.queue->Wait(blocked.Get(),1),"hold owned queue");
    for(unsigned n=0;n<3;n++)Require(gpu.present(f.swap.Get(),f.queue.Get(),v,GetTickCount64())==mp::D3D12Draw::Drawn,"pending reads do not require another upload");
    auto pending=gpu.transferStats();
    if(!measure)Require(pending.uploadBytes==initial.uploadBytes,"in-flight immutable texture is shared without overwriting its upload storage");
    PendingPixel oldPixels(f);
    v=frame(301,128,64,0x80008000);
    Require(gpu.present(f.swap.Get(),f.queue.Get(),v,GetTickCount64())==mp::D3D12Draw::Drawn,"new content uses a retired texture slot while old reads are pending");
    PendingPixel newPixels(f);
    Check(blocked->Signal(1),"release owned queue");f.wait();
    auto oldPixel=oldPixels.pixel(),newPixel=newPixels.pixel();
    Require(oldPixel[0]>=238&&oldPixel[1]==0,"queued old draws retain their original red texture and descriptor");
    Require(newPixel[0]>=118&&newPixel[0]<=121&&newPixel[1]>=127&&newPixel[1]<=129,"queued new draw uses its own green texture");
    auto index=f.swap->GetCurrentBackBufferIndex();f.submit();f.wait();
    Require(gpu.present(f.swap.Get(),f.queue.Get(),v,GetTickCount64())==mp::D3D12Draw::Drawn,"new frame remains reusable after retirement");
    f.present();auto pixels=ReadPixels(f,index);auto p=pixels.data()+(20*f.width+20)*4;
    Require(p[0]==0&&p[1]>=127&&p[1]<=129,"in-flight old frame never corrupts new pixels");
    Require(gpu.reset(),"final GPU resources retire");
    std::cout<<"REUSE_PIXELS checks="<<checks<<" passed measure="<<measure<<std::endl;return 0;
}catch(std::exception const& e){std::cerr<<"FAIL "<<e.what()<<std::endl;return 1;}}
