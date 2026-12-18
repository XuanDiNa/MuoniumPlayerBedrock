package com.muoniumplayer.core.ncm.music;

import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import repackage.com.jsyn.data.ProgressivePcmSample;

import java.net.InetSocketAddress;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Map;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicReference;

import static org.junit.jupiter.api.Assertions.*;

class Upstream275StreamTest {
    @TempDir Path directory;

    @org.junit.jupiter.api.BeforeAll static void loadDecoderForTransportFixtures() throws Exception {
        // Test transport readiness independently of first-use DLL extraction.
        // Production falls back to its seekable route when that cold load
        // exceeds ProgressiveMusic's five-second preparation budget.
        com.muoniumplayer.core.audio.ffmpeg.FfmpegRuntime.ensureLoaded();
    }

    private static byte[] wave(int seconds) {
        int frames=seconds*48_000,bytes=frames*2;
        var b=ByteBuffer.allocate(44+bytes).order(ByteOrder.LITTLE_ENDIAN);
        b.putInt(0x46464952).putInt(36+bytes).putInt(0x45564157).putInt(0x20746d66).putInt(16);
        b.putShort((short)1).putShort((short)1).putInt(48_000).putInt(96_000).putShort((short)2).putShort((short)16);
        b.putInt(0x61746164).putInt(bytes);
        for(int i=0;i<frames;i++) b.putShort((short)8192);
        return b.array();
    }

    @Test void playbackBecomesReadyBeforeDownloadAndDecodesPastSixtyFourSeconds() throws Exception {
        assertTrue(ProgressivePcmSample.supported(), "Java 21 must use the common mapped backend");
        byte[] data=wave(70);
        var releaseTail=new CountDownLatch(1);
        var published=new CountDownLatch(1);
        var cachedAudio=directory.resolve("published.wav");
        var requests=new AtomicInteger();
        var receivedHeader=new AtomicReference<String>();
        var bytesSent=new AtomicInteger();
        var server=HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);
        server.createContext("/track",request->{
            requests.incrementAndGet();
            receivedHeader.set(request.getRequestHeaders().getFirst("X-Muon-Stream"));
            request.sendResponseHeaders(200,data.length);
            try(var out=request.getResponseBody()) {
                int head=1_048_576;
                out.write(data,0,head);out.flush();bytesSent.set(head);
                if(!releaseTail.await(12,TimeUnit.SECONDS))return;
                out.write(data,head,data.length-head);bytesSent.set(data.length);
            } catch(InterruptedException interrupted) {Thread.currentThread().interrupt();}
        });
        server.start();
        ProgressiveMusic stream=null;
        AudioPlayer deck=null;
        try {
            stream=ProgressiveMusic.open("http://127.0.0.1:"+server.getAddress().getPort()+"/track",
                    Map.of("X-Muon-Stream","kept"),70_000,directory,(file,type)->{
                        assertEquals("wav",type);
                        assertArrayEquals(data,Files.readAllBytes(file));
                        Files.move(file,cachedAudio);
                        published.countDown();
                        return cachedAudio.toFile();
                    });
            assertEquals("kept",receivedHeader.get());
            assertTrue(bytesSent.get()<data.length,"Ready must not mean fully downloaded");
            assertTrue(stream.pending());
            assertTrue(stream.stemSourcePending());
            assertNull(stream.stemSource());
            deck=new AudioPlayer(stream);
            assertTrue(deck.portableStemSourcePending());
            assertNull(deck.portableStemSource());
            releaseTail.countDown();
            assertTrue(published.await(12,TimeUnit.SECONDS));
            stream.awaitDecoded();
            assertNull(stream.failure());
            assertFalse(deck.portableStemSourcePending());
            assertEquals(cachedAudio.toFile(),deck.portableStemSource());
            assertArrayEquals(data,Files.readAllBytes(cachedAudio));
            assertEquals(1,requests.get(),"Stem input must reuse the existing download");
            var field=ProgressiveMusic.class.getDeclaredField("pcm");field.setAccessible(true);
            var pcm=(ProgressivePcmSample)field.get(stream);
            assertEquals(70*48_000,pcm.availableFrames());
            // FFmpeg's mono-to-stereo matrix uses a -3 dB gain per channel.
            assertEquals(.25/Math.sqrt(2),pcm.readDouble(65*48_000*2),.0001,"The PCM tail must remain readable past 1:04");
        } finally {
            releaseTail.countDown();
            if(deck!=null)deck.close();
            else if(stream!=null)stream.close();
            server.stop(0);
        }
        Files.delete(cachedAudio);
        assertNoSpools();
    }

    @Test void interruptedTransferNeverPublishesACompleteCacheEntry() throws Exception {
        byte[] data=wave(8);var cached=new AtomicInteger();
        var server=HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);
        server.createContext("/short",request->{
            request.sendResponseHeaders(200,data.length);
            try(var out=request.getResponseBody()) {out.write(data,0,96_044);}
            catch(java.io.IOException expected) {}
        });
        server.start();
        ProgressiveMusic stream=null;
        try {
            try {
                stream=ProgressiveMusic.open("http://127.0.0.1:"+server.getAddress().getPort()+"/short",
                        Map.of(),8_000,directory,(file,type)->{cached.incrementAndGet(); return null;});
                var field=ProgressiveMusic.class.getDeclaredField("worker");field.setAccessible(true);
                Thread worker=(Thread)field.get(stream);
                worker.join(20_000); // provider now has a 12s read timeout
                assertFalse(worker.isAlive(),"Interrupted transfer must finish within the network deadline");
                assertNotNull(stream.failure());
                assertFalse(stream.stemSourcePending());
                assertNull(stream.stemSource());
            } catch(java.io.IOException expected) {}
            assertEquals(0,cached.get());
        } finally {if(stream!=null)stream.close();server.stop(0);}
        assertNoSpools();
    }

    @Test @org.junit.jupiter.api.Timeout(30)
    void interruptedFfmpegStreamWaitsOnCurrentTrackInsteadOfAdvancingTheQueue() throws Exception {
        byte[] data=wave(70);var releaseTail=new CountDownLatch(1);
        var server=HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);
        server.createContext("/interrupt",request->{
            request.sendResponseHeaders(200,data.length);
            try(var out=request.getResponseBody()) {
                out.write(data,0,1_048_576);out.flush();
                releaseTail.await(12,TimeUnit.SECONDS);
            } catch(java.io.IOException expected) {}
              catch(InterruptedException stopped) {Thread.currentThread().interrupt();}
        });
        server.start();
        ProgressiveMusic stream=null;AudioPlayer deck=null;Thread owner=null;
        var previousQueue=CloudMusic.playList;var previousTrack=CloudMusic.currentlyPlaying;
        var previousPlayer=CloudMusic.player;var previousOwner=CloudMusic.playThread;int previousIndex=CloudMusic.curIdx;
        var playingField=CloudMusic.class.getDeclaredField("playing");playingField.setAccessible(true);
        var playing=(java.util.concurrent.atomic.AtomicBoolean)playingField.get(null);boolean previousPlaying=playing.get();
        var awaiting=CloudMusic.class.getDeclaredField("awaitingPlaybackAction");awaiting.setAccessible(true);
        boolean previousAwaiting=awaiting.getBoolean(null);
        try {
            stream=ProgressiveMusic.open("http://127.0.0.1:"+server.getAddress().getPort()+"/interrupt",
                    Map.of(),70_000,directory,(file,type)->fail("Incomplete audio cannot enter the cache"));
            deck=new AudioPlayer(stream);
            releaseTail.countDown();
            var worker=ProgressiveMusic.class.getDeclaredField("worker");worker.setAccessible(true);
            ((Thread)worker.get(stream)).join(12_000);
            assertNotNull(stream.failure());
            assertEquals(3,deck.bedrockProgressiveTick(),"The new transport must reach the existing failure handler");
            var nextRequests=new AtomicInteger();
            var current=new com.muoniumplayer.core.ncm.music.dto.Music("Current",null,null,275001L,
                    java.util.List.of(),java.util.List.of(),null,70_000L,0L,0L,java.util.List.of()) {
                @Override public long getId(){return 275001;}
                @Override public String getStableKey(){return "stream-275-current";}
                @Override public String getName(){return "Interrupted owned stream";}
            };
            var next=new com.muoniumplayer.core.ncm.music.dto.Music("Next",null,null,275002L,
                    java.util.List.of(),java.util.List.of(),null,70_000L,0L,0L,java.util.List.of()) {
                @Override public long getId(){return 275002;}
                @Override public String getStableKey(){return "stream-275-next";}
                @Override public com.muoniumplayer.core.utils.Tuple<String,String> getPlayUrl(){nextRequests.incrementAndGet();return null;}
            };
            CloudMusic.playList=new java.util.concurrent.CopyOnWriteArrayList<>(java.util.List.of(current,next));
            CloudMusic.currentlyPlaying=current;CloudMusic.curIdx=0;
            var constructor=Class.forName(CloudMusic.class.getName()+"$PlayThread").getDeclaredConstructor(java.util.List.class,int.class);
            constructor.setAccessible(true);owner=(Thread)constructor.newInstance(CloudMusic.playList,0);
            CloudMusic.playThread=owner;CloudMusic.player=deck;
            set(owner,"ownedPlayer",deck);
            set(owner,"session",new PlaybackSession(CloudMusic.generation.get(),current.getStableKey(),current.getId()));
            set(owner,"automixHandover",true);playing.set(true);
            owner.run();
            assertEquals(0,CloudMusic.curIdx);
            assertSame(current,CloudMusic.currentlyPlaying);
            assertEquals(0,nextRequests.get(),"An interrupted stream must not resolve the next song");
            assertTrue(awaiting.getBoolean(null));assertFalse(playing.get());
        } finally {
            releaseTail.countDown();
            if(owner!=null) {
                var cancel=owner.getClass().getDeclaredMethod("cancelPlayback");cancel.setAccessible(true);cancel.invoke(owner);
            }
            if(deck!=null)deck.close();else if(stream!=null)stream.close();
            server.stop(0);
            playing.set(previousPlaying);awaiting.setBoolean(null,previousAwaiting);
            CloudMusic.playList=previousQueue;CloudMusic.currentlyPlaying=previousTrack;
            CloudMusic.player=previousPlayer;CloudMusic.playThread=previousOwner;CloudMusic.curIdx=previousIndex;
        }
        assertNoSpools();
    }

    private static void set(Object target,String name,Object value) throws Exception {
        var field=target.getClass().getDeclaredField(name);field.setAccessible(true);field.set(target,value);
    }

    private void assertNoSpools() throws Exception {
        // Cancellation does not block the UI: an active HTTP read retires on
        // its documented 8-second read timeout before removing the raw spool.
        for(int i=0;i<600;i++) {
            try(var files=Files.list(directory)) {if(files.findAny().isEmpty())return;}
            Thread.sleep(20);
        }
        try(var files=Files.list(directory)) {assertEquals(0,files.count());}
    }
}
