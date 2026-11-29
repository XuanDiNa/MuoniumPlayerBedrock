package com.muoniumplayer.bedrock;

import com.muoniumplayer.core.ncm.music.MusicPlatform;
import java.util.List;

/** UI hints, never geolocation, authorization, streaming or active playback control. */
public final class MusicSourcePreferences {
    private MusicSourcePreferences(){}
    public static MusicPlatform defaultPlatform(){return defaultPlatform(UiLanguage.global().locale());}
    public static MusicPlatform defaultPlatform(String locale){return locale.startsWith("zh-")?MusicPlatform.NETEASE:MusicPlatform.YOUTUBE;}
    public static MusicPlatform resolve(String saved,String locale){
        if(saved!=null)try{return MusicPlatform.valueOf(saved);}catch(IllegalArgumentException invalid){}
        return defaultPlatform(locale);
    }
    public static List<MusicPlatform> order(){return order(UiLanguage.global().locale());}
    public static List<MusicPlatform> order(String locale){
        return locale.startsWith("zh-")
            ?List.of(MusicPlatform.NETEASE,MusicPlatform.QQ,MusicPlatform.BODIAN,MusicPlatform.KUGOU,MusicPlatform.YOUTUBE,MusicPlatform.BILIBILI,MusicPlatform.QISHUI,MusicPlatform.SPOTIFY,MusicPlatform.APPLE)
            :List.of(MusicPlatform.YOUTUBE,MusicPlatform.SPOTIFY,MusicPlatform.APPLE,MusicPlatform.NETEASE,MusicPlatform.QQ,MusicPlatform.BODIAN,MusicPlatform.KUGOU,MusicPlatform.BILIBILI,MusicPlatform.QISHUI);
    }
    public static boolean chineseService(MusicPlatform platform){
        return switch(platform){case NETEASE,QQ,KUGOU,KUWO,MIGU,BILIBILI,QISHUI,BODIAN->true;default->false;};
    }
    public static String notice(MusicPlatform platform){
        if(platform==MusicPlatform.SPOTIFY)return UiLanguage.tr("Spotify 提供搜索与歌单；播放通过其他音源匹配，可能找不到对应曲目。");
        if(platform==MusicPlatform.APPLE)return UiLanguage.tr("完整播放取决于账号、订阅及可用播放引擎；部分内容可能仅提供试听。");
        if(chineseService(platform))return UiLanguage.tr("此平台主要面向中国大陆；部分歌曲可能受地区、账号或订阅限制。");
        if(platform==MusicPlatform.YOUTUBE)return UiLanguage.tr("可用性取决于当地网络与 YouTube 服务；部分歌曲可能需要登录。");
        return "";
    }
}
