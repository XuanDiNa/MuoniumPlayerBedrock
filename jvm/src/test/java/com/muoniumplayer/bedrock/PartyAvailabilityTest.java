package com.muoniumplayer.bedrock;

import com.muoniumplayer.party.MpPartyClient;
import com.muoniumplayer.party.direct.MpHostRouter;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class PartyAvailabilityTest {
    @Test void companionIdentityAloneDoesNotMakeAnUnavailableTransportProbeable() throws Exception {
        var host=MpHostRouter.wrap(PartyBridge.host(new PartyBridge.Identity(UUID.randomUUID(),"Fixture")));
        assertNotNull(host.selfUuid(),"Direct rooms still need the local companion identity");
        MpPartyClient.bind(host);
        try {
            var inGame=MpPartyClient.class.getDeclaredMethod("inGame");inGame.setAccessible(true);
            assertFalse((boolean)inGame.invoke(null),"A local identity must not probe the unsupported Bedrock server payload route");
        } finally {MpPartyClient.onDisconnect();}
    }
}
