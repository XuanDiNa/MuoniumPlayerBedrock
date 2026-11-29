package com.muoniumplayer.bedrock;

import com.muoniumplayer.core.ncm.music.MusicPlatform;
import com.muoniumplayer.core.screens.ncm.NCMPlayerConfig;

/** Runs only in an owned temporary working directory, with no user settings. */
public final class UiLanguageFirstRunProbe {
    public static void main(String[] args){
        UiLanguage.global().select(args[0]);
        MusicPlatform expected=args[1].equals("new")?MusicSourcePreferences.defaultPlatform(args[0]):MusicPlatform.QQ;
        if(NCMPlayerConfig.getMusicSourcePlatform()!=expected)throw new AssertionError("Wrong first-run or saved source");
        NCMPlayerConfig.setMusicSourcePlatform(MusicPlatform.QQ);
        UiLanguage.global().select(args[0].startsWith("zh-")?"en-US":"zh-TW");
        if(NCMPlayerConfig.getMusicSourcePlatform()!=MusicPlatform.QQ)throw new AssertionError("Language changed saved source");
    }
}
