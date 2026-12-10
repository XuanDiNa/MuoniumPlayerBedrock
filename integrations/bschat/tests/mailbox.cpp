// SPDX-License-Identifier: Apache-2.0
#include "../bridge/MusicMailbox.h"
#include <cstdio>
#include <thread>
#include <atomic>
#include <iostream>
using namespace muonium::bschat;
static int failures=0;
#define CHECK(x) do { if(!(x)){std::printf("FAIL line %d: %s\n",__LINE__,#x);++failures;} } while(0)
struct Publisher {
    HANDLE mapping{},lock{};Mailbox* view{};
    Publisher(){
        auto name=L"Local\\Muonium-BSChat-"+std::to_wstring(GetCurrentProcessId());
        mapping=OpenFileMappingW(FILE_MAP_ALL_ACCESS,FALSE,name.c_str());
        lock=OpenMutexW(SYNCHRONIZE|MUTEX_MODIFY_STATE,FALSE,(name+L"-lock").c_str());
        view=static_cast<Mailbox*>(MapViewOfFile(mapping,FILE_MAP_ALL_ACCESS,0,0,sizeof(Mailbox)));
    }
    void publish(float x){
        WaitForSingleObject(lock,INFINITE);
        auto& h=view->header;auto n=h.written;
        auto& s=view->slots[n%Slots];s.sequence=n+1;s.tick=GetTickCount64();
        std::fill_n(s.samples,Frame,x);h.enabled=1;h.publisherSession=h.session;h.heartbeat=GetTickCount64();h.written=n+1;
        ReleaseMutex(lock);
    }
    ~Publisher(){if(view)UnmapViewOfFile(view);if(mapping)CloseHandle(mapping);if(lock)CloseHandle(lock);}
};
int main(int argc,char** argv){
    if(argc>1&&std::string(argv[1])=="--serve"){
        MusicMailbox owner;if(!owner.open())return 2;
        std::atomic<bool> running=true,ready=true;std::atomic<unsigned> settings=0;
        std::thread tick([&]{while(running){if(owner.update(ready))++settings;Sleep(10);}});
        std::cout<<GetCurrentProcessId()<<std::endl;
        std::string command;float samples[Frame]{};std::thread contention;std::atomic<bool> acquired=false;
        auto lockName=L"Local\\Muonium-BSChat-"+std::to_wstring(GetCurrentProcessId())+L"-lock";
        HANDLE busyLock=OpenMutexW(SYNCHRONIZE|MUTEX_MODIFY_STATE,FALSE,lockName.c_str());
        while(std::getline(std::cin,command)){
            if(command=="read"){bool got=owner.consume(samples,Frame);std::cout<<got<<" "<<samples[0]<<std::endl;}
            else if(command=="off"){ready=false;owner.reset();std::cout<<"ok"<<std::endl;}
            else if(command=="on"){ready=true;std::cout<<"ok"<<std::endl;}
            else if(command=="settings")std::cout<<settings.load()<<std::endl;
            else if(command=="busy"){
                if(contention.joinable())contention.join();
                acquired=false;
                contention=std::thread([&]{WaitForSingleObject(busyLock,INFINITE);acquired=true;Sleep(120);ReleaseMutex(busyLock);});
                while(!acquired)Sleep(1);std::cout<<"ok"<<std::endl;
            }
            else if(command=="quit")break;
        }
        if(contention.joinable())contention.join();CloseHandle(busyLock);
        running=false;tick.join();return 0;
    }
    MusicMailbox owner;CHECK(owner.open());Publisher pub;CHECK(pub.view!=nullptr);
    float out[Frame]{};
    pub.publish(.3f);CHECK(!owner.consume(out,Frame)); // not ready
    owner.update(true);pub.publish(.3f);CHECK(owner.consume(out,Frame));CHECK(std::abs(out[0]-.3f)<1e-6f);
    CHECK(!owner.consume(out,Frame)); // never repeat a frame
    pub.publish(NAN);CHECK(owner.consume(out,Frame));for(float x:out)CHECK(x==0);
    pub.publish(INFINITY);CHECK(owner.consume(out,Frame));for(float x:out)CHECK(x==0);
    pub.publish(9);CHECK(owner.consume(out,Frame));CHECK(out[0]==1);
    owner.update(false);CHECK(!owner.consume(out,Frame));owner.update(true);CHECK(!owner.consume(out,Frame));
    pub.publish(.7f);pub.view->header.heartbeat=0;
    owner.update(true); // a live game tick must not refresh a dead Java publisher
    CHECK(!owner.consume(out,Frame));
    pub.publish(.5f);std::atomic<bool> locked=false,release=false;
    std::thread other([&]{WaitForSingleObject(pub.lock,INFINITE);locked=true;while(!release)Sleep(1);ReleaseMutex(pub.lock);});
    while(!locked)Sleep(1);
    auto start=GetTickCount64();CHECK(!owner.consume(out,Frame));CHECK(GetTickCount64()-start<30);
    release=true;other.join();
    owner.reset();CHECK(!owner.consume(out,Frame));
    owner.update(true);pub.publish(.2f);
    auto generation=pub.view->header.session;pub.view->header.publisherSession=generation-1;
    CHECK(!owner.consume(out,Frame));
    pub.view->header.publisherSession=generation;pub.publish(.2f);
    pub.view->header.ownerHeartbeat=0;owner.heartbeat(true);
    CHECK(owner.consume(out,Frame)); // continuing audio survives a paused game tick
    pub.publish(.3f);pub.view->header.magic=0;CHECK(!owner.consume(out,Frame));
    pub.view->header.magic=Magic;owner.reset();
    std::printf("mailbox failures=%d\n",failures);return failures?1:0;
}
