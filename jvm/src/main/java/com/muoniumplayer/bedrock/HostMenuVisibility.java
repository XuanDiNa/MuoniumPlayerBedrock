package com.muoniumplayer.bedrock;

import com.sun.jna.platform.win32.Kernel32;
import com.sun.jna.platform.win32.WinNT.HANDLE;

/** Read-only state from the native ModMenu API; never consumes a key/action. */
final class HostMenuVisibility implements AutoCloseable {
    private HANDLE state;
    HostMenuVisibility(String prefix) {
        if(!prefix.matches("Local\\\\MuoniumBedrock-[0-9a-f]{32}"))throw new IllegalArgumentException("Control identity");
        // Optional for older native hosts. Only the native owner sets/resets it.
        state=Kernel32.INSTANCE.OpenEvent(0x00100000,false,prefix+"-16");
    }
    boolean isOpen(){return state!=null&&Kernel32.INSTANCE.WaitForSingleObject(state,0)==0;}
    @Override public void close(){if(state!=null){Kernel32.INSTANCE.CloseHandle(state);state=null;}}
}
