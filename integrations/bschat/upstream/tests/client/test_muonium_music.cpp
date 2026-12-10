// SPDX-License-Identifier: AGPL-3.0-or-later
// Muonium integration changes, 2026. Upstream test harness retained.
#include "Harness.h"
#include "client/entry/ClientRuntime.h"
#include "client/audio/WasapiAudio.h"
#include <algorithm>
#include <cmath>
#include <atomic>
#include <thread>
#include "server/entry/ServerRuntime.h"
using namespace bsc;
namespace {
struct MusicTransport: pipeline::ITransport {
    std::vector<protocol::Message> out;MessageHandler h;
    std::vector<std::pair<protocol::PlayerId,protocol::Message>> addressed;
    void send(protocol::PlayerId const& peer,protocol::Message const& m)override{out.push_back(m);addressed.emplace_back(peer,m);}
    void setMessageHandler(MessageHandler x)override{h=std::move(x);}
};
struct MusicPlayer:client::IPlayerState{protocol::PlayerId playerId()const override{return{};}client::Position position()const override{return{};}};
struct MusicClock:client::IClock{int64_t nowMs()const override{return 1000;}};
}
TEST(MuoniumDefaultsNeverOpenMicrophoneOrBindKeys){
    config::ClientConfig c;EXPECT_FALSE(c.captureEnabled);EXPECT_EQ(c.pttKey,0u);EXPECT_EQ(c.settingsKey,0u);
    client::audio::WasapiAudioConfig device;EXPECT_FALSE(device.captureEnabled);
}
TEST(MuoniumMusicWithoutMicUsesActualOpusAndStops){
    MusicTransport t;MusicPlayer p;MusicClock c;client::ClientRuntime r(t,p,c,{});
    bool music=true;
    r.setMusicSource([&](float* out,size_t count){for(size_t i=0;i<count;i++)out[i]=music?.1f*std::sin(i*.13f):0;return music;});
    float mic[960];std::fill_n(mic,960,.9f);
    r.start();r.submitCapture(mic,960,true);EXPECT_EQ(r.sentAudioFrames(),0u);
    t.h({},protocol::WelcomeMessage{1,48000,20,false,protocol::CapabilityPtt});
    r.submitCapture(mic,960,true);EXPECT_EQ(r.sentAudioFrames(),1u);EXPECT_FALSE(r.talking());
    codec::OpusDecoder decoder(48000,1,960);float decoded[960]{};bool found=false;
    for(auto const& m:t.out)if(auto a=std::get_if<protocol::AudioDataMessage>(&m)){
        EXPECT_EQ(decoder.decode(a->opusData.data(),a->opusData.size(),decoded,960),960);found=true;
        float peak=0;for(float x:decoded){EXPECT_TRUE(std::isfinite(x));peak=std::max(peak,std::abs(x));}
        EXPECT_TRUE(peak>.02f);EXPECT_TRUE(peak<.25f); // no closed mic and no speech AGC on music
    }
    EXPECT_TRUE(found);music=false;r.submitCapture(mic,960,true);EXPECT_EQ(r.sentAudioFrames(),1u);
    r.stop();music=true;r.submitCapture(mic,960,true);EXPECT_EQ(r.sentAudioFrames(),1u);
}
TEST(MuoniumClosedMicrophoneCannotTransmitEvenWithPtt){
    MusicTransport t;MusicPlayer p;MusicClock c;client::ClientRuntime r(t,p,c,{});r.start();
    t.h({},protocol::WelcomeMessage{1,48000,20,false,protocol::CapabilityPtt});
    float mic[960];std::fill_n(mic,960,.9f);r.setPttPressed(true);r.submitCapture(mic,960,true);
    EXPECT_EQ(r.sentAudioFrames(),0u);
}
TEST(MuoniumExplicitMicrophoneAndMusicShareOneClippedOpusStream){
    MusicTransport t;MusicPlayer p;MusicClock c;config::ClientConfig settings;settings.captureEnabled=true;
    client::ClientRuntime r(t,p,c,settings);r.start();
    t.h({},protocol::WelcomeMessage{1,48000,20,false,protocol::CapabilityPtt});
    r.setMusicSource([](float* out,size_t n){for(size_t i=0;i<n;i++)out[i]=.08f*std::sin(i*.13f);return true;});
    float mic[960];for(size_t i=0;i<960;i++)mic[i]=.1f*std::sin(i*.07f);
    r.setPttPressed(true);r.submitCapture(mic,960,true);
    EXPECT_TRUE(r.talking());EXPECT_EQ(r.sentAudioFrames(),1u);
    r.setPttPressed(false);r.submitCapture(mic,960,true);
    EXPECT_FALSE(r.talking());EXPECT_EQ(r.sentAudioFrames(),2u); // music keeps going after PTT release
    r.setMusicSource({});r.submitCapture(mic,960,true);EXPECT_EQ(r.sentAudioFrames(),2u);
    unsigned packets=0;codec::OpusDecoder decoder(48000,1,960);float decoded[960]{};
    for(auto const& message:t.out)if(auto audio=std::get_if<protocol::AudioDataMessage>(&message)){
        ++packets;EXPECT_EQ(decoder.decode(audio->opusData.data(),audio->opusData.size(),decoded,960),960);
        for(float value:decoded)EXPECT_TRUE(std::isfinite(value)&&std::abs(value)<1.1f);
    }
    EXPECT_EQ(packets,2u);
}
TEST(MuoniumMusicRespectsVoiceDisabledAndSanitizesPcm){
    MusicTransport t;MusicPlayer p;MusicClock c;config::ClientConfig config;config.voiceEnabled=false;
    client::ClientRuntime r(t,p,c,config);r.start();t.h({},protocol::WelcomeMessage{1,48000,20,false,protocol::CapabilityPtt});
    r.setMusicSource([](float* out,size_t n){std::fill_n(out,n,NAN);return true;});float zero[960]{};
    r.submitCapture(zero,960,false);EXPECT_EQ(r.sentAudioFrames(),0u);
}
TEST(MuoniumActualWasapiSilentCadenceDoesNotOpenMicrophone){
    client::audio::WasapiAudioConfig config;config.captureEnabled=false;
    client::audio::WasapiAudioDevice device(config);std::atomic<unsigned> frames=0,privateFrames=0;
    device.setCaptureCallback([&](auto const& frame){
        if(frame.microphone)++privateFrames;
        if(frame.samples.size()==960)++frames;
    });
    device.start();
    for(int i=0;i<100&&frames<3;i++)std::this_thread::sleep_for(std::chrono::milliseconds(10));
    EXPECT_FALSE(device.captureActive());device.stop();EXPECT_EQ(privateFrames.load(),0u);EXPECT_TRUE(frames>=3);
}
TEST(MuoniumMusicTraversesServerMixerWithoutSelfEcho){
    MusicTransport clientTransport,serverTransport;MusicPlayer player;MusicClock clock;
    client::ClientRuntime client(clientTransport,player,clock,{});
    server::ServerRuntime server(serverTransport,{});
    protocol::PlayerId sender{},receiver{};sender[0]=1;receiver[0]=2;
    client.setMusicSource([](float* out,size_t n){for(size_t i=0;i<n;i++)out[i]=.1f*std::sin(i*.13f);return true;});
    client.start();
    auto hello=std::get<protocol::HelloMessage>(clientTransport.out[0]);hello.playerId=sender;
    server.handleMessage(sender,hello);
    for(auto const& message:serverTransport.out)if(auto welcome=std::get_if<protocol::WelcomeMessage>(&message))clientTransport.h({},*welcome);
    hello.playerId=receiver;server.handleMessage(receiver,hello);
    float silent[960]{};clientTransport.out.clear();
    for(int i=0;i<6;i++)client.submitCapture(silent,960,false);
    for(auto const& message:clientTransport.out)server.handleMessage(sender,message);
    auto now=std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();
    server.tickOnce(now);server.drainPending();
    codec::OpusDecoder decoder(48000,1,960);float decoded[960]{};unsigned heard=0,echo=0;
    for(auto const& [peer,message]:serverTransport.addressed)if(auto mix=std::get_if<protocol::MixStreamMessage>(&message)){
        if(peer==sender)++echo;
        if(peer==receiver){
            EXPECT_EQ(decoder.decode(mix->opusData.data(),mix->opusData.size(),decoded,960),960);
            double energy=0;for(float x:decoded)energy+=x*x;
            if(energy>.001)++heard;
        }
    }
    EXPECT_TRUE(heard>0);EXPECT_EQ(echo,0u);
}
