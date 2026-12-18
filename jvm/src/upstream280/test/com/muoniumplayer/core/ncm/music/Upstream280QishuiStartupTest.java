package com.muoniumplayer.core.ncm.music;

import org.junit.jupiter.api.*;
import org.junit.jupiter.api.io.TempDir;
import java.lang.reflect.Field;
import java.net.ServerSocket;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import static org.junit.jupiter.api.Assertions.*;

/** Real owned Node child, temporary files and loopback port; never starts the signing backend. */
@Timeout(25)
class Upstream280QishuiStartupTest {
    @TempDir Path root;
    final List<Process> children = new CopyOnWriteArrayList<>();
    final Map<String, Object> saved = new HashMap<>();
    String previousBase, previousDownload;
    static Field field(Class<?> type, String name) throws Exception {
        var f = type.getDeclaredField(name); f.setAccessible(true); return f;
    }
    @BeforeEach void prepare() throws Exception {
        for (String name : new String[]{"ownedProcess", "lastSpawnAtMillis"}) {
            var f = field(QishuiBackendLifecycle.class, name); saved.put(name, f.get(null));
            f.set(null, name.equals("ownedProcess") ? null : 0L);
        }
        previousBase = System.getProperty("muonium.qishui.backend");
        previousDownload = System.getProperty("muonium.qishui.autoDownload");
        System.setProperty("muonium.qishui.autoDownload", "false");
        int port; try (var socket = new ServerSocket(0, 0, java.net.InetAddress.getLoopbackAddress())) { port = socket.getLocalPort(); }
        System.setProperty("muonium.qishui.backend", "http://127.0.0.1:" + port);
        Files.copy(Path.of(System.getProperty("muonium.qishui.fixtureNode", "C:/Program Files/nodejs/node.exe")), root.resolve("qishui-backend.exe"));
        Files.writeString(root.resolve("server.mjs"), """
            import http from 'node:http'; import fs from 'node:fs';
            fs.appendFileSync('starts.txt', process.pid + '\\n');
            setTimeout(() => http.createServer((req,res) => {
              res.setHeader('Content-Type','application/json');
              res.end(JSON.stringify(req.url === '/api/health' ? {ok:true,has_cookie:false}
                : {http_status:200,body:{status_code:0,feed_mode_bar:{feed_mode:[]},feed_mode_block:[]}}));
            }).listen(PORT,'127.0.0.1'), 700);
            """.replace("PORT", Integer.toString(port)));
    }
    @AfterEach void cleanup() throws Exception {
        var owned = (Process)field(QishuiBackendLifecycle.class,"ownedProcess").get(null);
        if (owned != null) children.add(owned);
        for (Process child : children) { child.destroyForcibly(); child.waitFor(3, TimeUnit.SECONDS); }
        for (String name : saved.keySet()) field(QishuiBackendLifecycle.class, name).set(null, saved.get(name));
        restore("muonium.qishui.backend", previousBase); restore("muonium.qishui.autoDownload", previousDownload);
        QishuiBackend.invalidateProbe();
    }
    static void restore(String key, String value) { if (value == null) System.clearProperty(key); else System.setProperty(key,value); }

    @Test void lifecycleAndInstallerCannotSpawnTwoChildrenDuringColdStart() throws Exception {
        var pool = Executors.newFixedThreadPool(2);
        try {
            var barrier = new CyclicBarrier(2);
            var first = pool.submit(() -> { barrier.await(); var p=QishuiBackendLifecycle.spawn(root.toFile()); if(p!=null)children.add(p); return p; });
            var second = pool.submit(() -> { barrier.await(); var p=QishuiBackendLifecycle.spawn(root.toFile()); if(p!=null)children.add(p); return p; });
            Process a=first.get(), b=second.get();
            assertEquals(1, (a==null?0:1)+(b==null?0:1), "Probe, spawn and ownership registration must be one operation");
            assertSame(a==null?b:a,field(QishuiBackendLifecycle.class,"ownedProcess").get(null));
        } finally { pool.shutdownNow(); }
    }

    @Test void recommendationWaitsForTheStartingBackendInsteadOfCachingConnectionFailure() throws Exception {
        var cache=field(QishuiMusicService.class,"feedModesCache"); Object old=cache.get(null);
        var retry=field(QishuiMusicService.class,"FEED_MODES_RETRY_AFTER"); long oldRetry=retry.getLong(null);
        try {
            cache.set(null,null); retry.setLong(null,0);
            Process child=QishuiBackendLifecycle.spawn(root.toFile()); children.add(child);
            QishuiBackendLifecycle.adoptOwnedProcess(child);
            QishuiMusicService.refreshFeedModesAsync();
            long deadline=System.nanoTime()+8_000_000_000L;
            while(cache.get(null)==null && System.nanoTime()<deadline)Thread.sleep(30);
            assertNotNull(cache.get(null), "A normal backend startup must not become a 30-second recommendation failure");
        } finally { cache.set(null,old); retry.setLong(null,oldRetry); }
    }

    @Test void aHealthyManualBackendIsReusedWithoutTakingProcessOwnership() throws Exception {
        var uri=java.net.URI.create(QishuiBackend.baseUrl());
        var server=com.sun.net.httpserver.HttpServer.create(new java.net.InetSocketAddress("127.0.0.1",uri.getPort()),0);
        server.createContext("/api/health",e->{try(e){byte[] bytes="{\"ok\":true}".getBytes();e.sendResponseHeaders(200,bytes.length);e.getResponseBody().write(bytes);}});
        server.start();
        try {
            Process extra=QishuiBackendLifecycle.spawn(root.toFile()); if(extra!=null)children.add(extra);
            assertNull(extra,"A healthy manually started service must not receive a competing child");
            assertNull(field(QishuiBackendLifecycle.class,"ownedProcess").get(null));
        } finally {server.stop(0);}
    }

    @Test void aDeadOwnedChildCanBeRestartedWithoutWaitingForTheOldCooldown() throws Exception {
        Process first=QishuiBackendLifecycle.spawn(root.toFile()); children.add(first);
        assertNotNull(first);first.destroyForcibly();assertTrue(first.waitFor(3,TimeUnit.SECONDS));
        Process second=QishuiBackendLifecycle.spawn(root.toFile()); if(second!=null)children.add(second);
        assertNotNull(second);assertNotEquals(first.pid(),second.pid());
        assertSame(second,field(QishuiBackendLifecycle.class,"ownedProcess").get(null));
    }
}
