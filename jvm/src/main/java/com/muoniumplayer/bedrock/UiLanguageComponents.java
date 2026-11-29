package com.muoniumplayer.bedrock;

import com.muoniumplayer.core.management.UiFont;
import java.util.Locale;
import java.util.regex.Pattern;

/** Presentation for managed components only. Font names and paths stay raw. */
public final class UiLanguageComponents {
    private UiLanguageComponents(){}
    private static final Pattern LOADING=Pattern.compile("正在加载 (.*)…",Pattern.DOTALL);
    private static final String FALLBACK="（这款字体没有汉字，中文仍由内置字体绘制）";
    private static final String[] PREFIXES={"枚举系统字体失败：","导入失败：","建不了目录 ","字体目录：","打不开目录，路径是 "};
    public static String format(String template,Object... values){
        return String.format(Locale.ROOT,UiLanguage.tr(template),values);
    }
    public static String component(String value){
        if(value!=null&&value.startsWith("Folia · "))return "Folia · "+UiLanguage.tr(value.substring(8));
        return UiLanguage.tr(value);
    }
    public static String fontName(UiFont font){return font.isBuiltin()?UiLanguage.tr("内置字体"):font.getDisplayName();}
    public static String fontDescription(UiFont font){
        if(font.isBuiltin())return UiLanguage.tr("Noto Sans + Noto Sans CJK · 随 mod 打包");
        String text=UiLanguage.tr(font.hasCjk()?"含中文":"无中文（中文走内置字体）")
            +UiLanguage.tr(font.hasBold()?" · 有粗体":" · 粗体由描边模拟");
        return font.getFile()==null?text:text+" · "+font.getFile().getName();
    }
    public static String fontStatus(String raw){
        if(raw==null||raw.isEmpty())return raw;
        var loading=LOADING.matcher(raw);
        if(loading.matches())return format("正在加载 %s…",loading.group(1));
        if(raw.startsWith("已换成 ")){
            String name=raw.substring(4);boolean fallback=name.endsWith(FALLBACK);
            if(fallback)name=name.substring(0,name.length()-FALLBACK.length());
            return format(fallback?"已换成 %s（这款字体没有汉字，中文仍由内置字体绘制）":"已换成 %s",name);
        }
        String unreadable=" 读不出来";int split=raw.indexOf(unreadable);
        if(split>=0&&(split+unreadable.length()==raw.length()||raw.startsWith("：",split+unreadable.length())))
            return format("无法读取字体 %s",raw.substring(0,split))+raw.substring(split+unreadable.length());
        String invalid=" 不是能用的字体文件";
        if(raw.endsWith(invalid))return format("%s 不是能用的字体文件",raw.substring(0,raw.length()-invalid.length()));
        String dialog="这个版本打不开系统文件选择框，请把 ttf/otf 文件放进 ";
        if(raw.startsWith(dialog)&&raw.endsWith(" 再刷新"))
            return format("无法打开文件选择框；请把字体文件放进 %s 再刷新",raw.substring(dialog.length(),raw.length()-4));
        for(String prefix:PREFIXES)if(raw.startsWith(prefix))return UiLanguage.tr(prefix)+raw.substring(prefix.length());
        return UiLanguage.tr(raw);
    }
}
