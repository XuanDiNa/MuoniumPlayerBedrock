// SPDX-License-Identifier: Apache-2.0
// Independently authored local IPC boundary; no BSChat source in this file.
#pragma once
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <Windows.h>
#include <array>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <string>
#include <atomic>

namespace muonium::bschat {
inline constexpr std::uint32_t Magic=0x5342554d,Version=2,Rate=48000,Frame=960,Slots=8;
struct Slot { std::uint64_t sequence{},tick{};float samples[Frame]{}; };
struct Header {
    std::uint32_t magic=Magic,version=Version,bytes=30976,rate=Rate,channels=1,frame=Frame,slots=Slots,pid{};
    std::uint64_t session{};
    std::uint32_t ready{},enabled{};
    std::uint64_t written{},heartbeat{},ownerHeartbeat{};
    std::uint32_t openSettings{},reserved2{};
    std::uint64_t publisherSession{};
    std::uint32_t publisherPid{},reserved3{};
    std::uint8_t padding[32]{};
};
struct Mailbox {Header header;Slot slots[Slots];};
static_assert(sizeof(Header)==128 && sizeof(Slot)==3856 && sizeof(Mailbox)==30976);

class MusicMailbox {
    HANDLE mapping_{},mutex_{};Mailbox* view_{};
    std::uint64_t session_{},read_{};
    std::array<float,Frame> pending_{};std::size_t offset_=Frame;
    std::uint32_t settings_{};bool wasReady_{};
    std::atomic<bool> readyGate_{false},resetRequested_{true};
    bool enter(){if(!mutex_||!view_)return false;auto r=WaitForSingleObject(mutex_,0);return r==WAIT_OBJECT_0||r==WAIT_ABANDONED;}
public:
    MusicMailbox()=default;
    MusicMailbox(MusicMailbox const&)=delete;
    ~MusicMailbox(){close();}
    bool open(DWORD pid=GetCurrentProcessId()) {
        close();auto name=L"Local\\Muonium-BSChat-"+std::to_wstring(pid);
        mutex_=CreateMutexW(nullptr,FALSE,(name+L"-lock").c_str());
        if(!mutex_ || GetLastError()==ERROR_ALREADY_EXISTS){close();return false;}
        mapping_=CreateFileMappingW(INVALID_HANDLE_VALUE,nullptr,PAGE_READWRITE,0,sizeof(Mailbox),name.c_str());
        if(!mapping_ || GetLastError()==ERROR_ALREADY_EXISTS){close();return false;}
        view_=static_cast<Mailbox*>(MapViewOfFile(mapping_,FILE_MAP_ALL_ACCESS,0,0,sizeof(Mailbox)));
        if(!view_){close();return false;}
        *view_=Mailbox{};view_->header.pid=pid;reset();return true;
    }
    void close() {
        readyGate_=false;
        if(view_)UnmapViewOfFile(view_);view_=nullptr;
        if(mapping_)CloseHandle(mapping_);mapping_=nullptr;
        if(mutex_)CloseHandle(mutex_);mutex_=nullptr;
        offset_=Frame;read_=0;wasReady_=false;
    }
    void reset() {
        readyGate_=false;resetRequested_=true;
        if(!enter())return;
        ++session_;view_->header.session=session_;view_->header.ready=0;
        view_->header.enabled=0;view_->header.written=0;view_->header.heartbeat=0;
        view_->header.publisherSession=0;view_->header.ownerHeartbeat=GetTickCount64();
        read_=0;offset_=Frame;wasReady_=false;settings_=view_->header.openSettings;
        ReleaseMutex(mutex_);
    }
    bool update(bool ready) {
        readyGate_=ready;if(!ready)resetRequested_=true;
        if(!enter())return false;
        auto& h=view_->header;
        bool show=ready && h.openSettings!=settings_;
        settings_=h.openSettings;
        const bool reset=resetRequested_.exchange(false);
        if(ready!=wasReady_ || reset){++session_;h.session=session_;h.written=0;h.enabled=0;h.publisherSession=0;read_=0;offset_=Frame;}
        h.ready=ready?1:0;h.ownerHeartbeat=GetTickCount64();wasReady_=ready;
        ReleaseMutex(mutex_);return show;
    }
    bool consume(float* out,std::size_t count) {
        if(!out||count>Frame*3)return false;
        std::fill(out,out+count,0.0f);
        if(!readyGate_.load())return false;
        if(!enter())return false;
        auto& h=view_->header;auto now=GetTickCount64();bool any=false;
        if(h.magic!=Magic || h.version!=Version || h.bytes!=sizeof(Mailbox) || h.rate!=Rate || h.channels!=1 || h.frame!=Frame || h.slots!=Slots
           || !h.ready || !h.enabled || h.session!=session_ || h.publisherSession!=session_
           || !h.heartbeat || now<h.heartbeat || now-h.heartbeat>250
           || now<h.ownerHeartbeat || now-h.ownerHeartbeat>250){
            read_=h.written;offset_=Frame;ReleaseMutex(mutex_);return false;
        }
        if(h.written<read_ || h.written-read_>4){read_=h.written>2?h.written-2:0;offset_=Frame;}
        for(std::size_t i=0;i<count;i++) {
            if(offset_==Frame) {
                if(read_>=h.written)break;
                auto const& s=view_->slots[read_%Slots];++read_;
                if(s.sequence!=read_ || now<s.tick || now-s.tick>150){offset_=Frame;--i;continue;}
                std::copy_n(s.samples,Frame,pending_.data());offset_=0;
            }
            float x=pending_[offset_++];out[i]=std::isfinite(x)?std::clamp(x,-1.0f,1.0f):0.0f;any=true;
        }
        ReleaseMutex(mutex_);return any;
    }
    // Audio-worker lease; focus loss may pause world ticks while audio remains active.
    void heartbeat(bool ready){
        readyGate_=ready;
        if(!ready){resetRequested_=true;return;}
        if(!enter())return;
        if(view_->header.ready&&view_->header.session==session_)view_->header.ownerHeartbeat=GetTickCount64();
        ReleaseMutex(mutex_);
    }
};
}
