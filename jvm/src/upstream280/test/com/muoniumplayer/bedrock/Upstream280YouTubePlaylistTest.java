package com.muoniumplayer.bedrock;

import com.google.gson.*;
import com.muoniumplayer.core.ncm.music.YouTubeMusicService;
import org.junit.jupiter.api.*;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.CopyOnWriteArrayList;
import static org.junit.jupiter.api.Assertions.*;

/** The owned HTTP server rejects the same invalid browse ID as the real service. */
class Upstream280YouTubePlaylistTest {
    final YouTubeAccountRouteTest account = new YouTubeAccountRouteTest();
    @BeforeEach void save() throws Exception { account.save(); }
    @AfterEach void restore() throws Exception { account.restore(); }

    @Test void likedPlaylistUsesItsBrowseIdAndContinuationWithoutLosingItsPublicId() throws Exception {
        try (var origin = new YouTubeWindowRecoveryTest.Origin(new byte[0])) {
            var bodies = new CopyOnWriteArrayList<JsonObject>();
            origin.server.createContext("/music", e -> { try (e) {
                String response;
                if (e.getRequestMethod().equals("GET")) {
                    response = "<script>ytcfg.set({\"INNERTUBE_CONTEXT\":{\"client\":{\"clientName\":\"WEB_REMIX\",\"clientVersion\":\"1.20260101.06.00\"}}});</script>";
                } else {
                    var body = JsonParser.parseString(new String(e.getRequestBody().readAllBytes(), StandardCharsets.UTF_8)).getAsJsonObject();
                    bodies.add(body);
                    if (!body.has("continuation") && !"VLLM".equals(body.has("browseId") ? body.get("browseId").getAsString() : "")) {
                        e.sendResponseHeaders(400, -1); return;
                    }
                    response = body.has("continuation") ? row("owned-track2")
                        : "{\"contents\":" + row("owned-track1") + ",\"continuationItemRenderer\":{\"continuationEndpoint\":{\"continuationCommand\":{\"token\":\"owned-next\"}}}}";
                }
                byte[] bytes = response.getBytes(StandardCharsets.UTF_8);
                e.sendResponseHeaders(200, bytes.length); e.getResponseBody().write(bytes);
            }});
            account.installClient(origin);
            var result = YouTubeMusicService.getPlaylist("LM", 10);
            assertEquals(2, result.tracks.size(), "The liked playlist must survive the official browse-ID validation");
            assertEquals("LM", result.id);
            assertEquals("VLLM", bodies.getFirst().get("browseId").getAsString());
            assertEquals("owned-next", bodies.get(1).get("continuation").getAsString());
        }
    }

    @Test void publicLikedPlaylistUrlAndBrowseIdResolveToTheSamePlaylist() throws Exception {
        var method = YouTubeMusicService.class.getDeclaredMethod("normalizePlaylistId", String.class);
        method.setAccessible(true);
        for (String input : new String[]{"LM", "VLLM", "https://music.youtube.com/playlist?list=LM"})
            assertEquals("LM", method.invoke(null, input));
    }

    static String row(String id) {
        return "{\"musicResponsiveListItemRenderer\":{\"playlistItemData\":{\"videoId\":\"" + id
            + "\"},\"flexColumns\":[{\"musicResponsiveListItemFlexColumnRenderer\":{\"text\":{\"runs\":[{\"text\":\"Owned track\",\"navigationEndpoint\":{\"watchEndpoint\":{\"videoId\":\"" + id + "\"}}}]}}}]}}";
    }
}
