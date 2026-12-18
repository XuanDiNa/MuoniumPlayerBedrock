package com.muoniumplayer.bedrock;


import com.google.gson.stream.JsonReader;
import com.google.gson.stream.JsonToken;
import com.google.gson.Strictness;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

/** Explicit UI text only. Music metadata and user input must never pass through this service. */
public final class UiLanguage {
    private static final String[] TAGS={"system","zh-TW","zh-CN","en-US","ja-JP","ko-KR","de-DE","fr-FR","es-ES","pt-BR","ru-RU","id-ID","vi-VN"};
    private static final String[] LABELS={"System / 自動","繁體中文","简体中文","English","日本語","한국어","Deutsch","Français","Español","Português (Brasil)","Русский","Bahasa Indonesia","Tiếng Việt"};
    private static final int MAX_PACK_BYTES=2*1024*1024;
    private static final java.util.regex.Pattern HUD_UNIT=java.util.regex.Pattern.compile("([0-9]+(?:\\.[0-9]+)?) (秒|分钟|拍|格|行|根)");
    private static final java.util.regex.Pattern HUD_DOWNLOAD=java.util.regex.Pattern.compile("下载中 [0-9]+%");
    private static final java.util.regex.Pattern HUD_CUSTOM=java.util.regex.Pattern.compile("自定义 [0-9]+ 种");
    private static final List<String> HUD_PREFIXES=List.of("缓存位置 · ","重启生效 · ","模型位置: ","状态：","立即清理 · 当前 ","没有可回收的缓存 · 占用 ","系统镜像 · ");
    private static final List<String> HUD_MODELS=List.of("Beat This!","HTDemucs","HTDemucs 六轨","必要组件","ONNX 运行时");
    private static final class Holder {static final UiLanguage INSTANCE=new UiLanguage(Path.of("."),Locale.getDefault());}
    public static UiLanguage global(){return Holder.INSTANCE;}
    public static String tr(String text){return global().text(text);}
    public static String hud(String text){return global().hudText(text);}
    private final Path root,path;
    private final Locale system;
    private volatile String selection="system";
    private record Snapshot(String locale,Map<String,String> english,Map<String,String> translated){}
    private volatile Snapshot snapshot;

    public UiLanguage(Path root,Locale system){
        this.root=root.toAbsolutePath().normalize();this.system=Objects.requireNonNull(system);
        path=this.root.resolve("config/muonium/language.json");
        try {var stored=readFile(path);String tag=stored.get("language");if(tag!=null&&Arrays.asList(TAGS).contains(tag))selection=tag;}
        catch(IOException|RuntimeException invalid){/* Invalid preferences cannot prevent startup. */}
        reload();
    }
    public static String[] tags(){return TAGS.clone();}
    public static String[] choices(){return LABELS.clone();}
    public String selection(){return selection;}
    public String locale(){return snapshot.locale;}
    public boolean chinese(){return locale().startsWith("zh-");}
    public String label(){return LABELS[Arrays.asList(TAGS).indexOf(selection)];}
    public synchronized void selectLabel(String label){int i=Arrays.asList(LABELS).indexOf(label);if(i<0)throw new IllegalArgumentException("Unknown UI language");select(TAGS[i]);}
    public synchronized void next(){select(TAGS[(Arrays.asList(TAGS).indexOf(selection)+1)%TAGS.length]);}
    public synchronized void select(String tag){
        if(!Arrays.asList(TAGS).contains(tag))throw new IllegalArgumentException("Unknown UI language");
        Path temporary=null;
        try {
            SessionMedia.requirePlainRoot(path.getParent());Files.createDirectories(path.getParent());
            if(SessionMedia.isLink(path))throw new IOException("Language preference is a link");
            temporary=Files.createTempFile(path.getParent(),".language-",".tmp");
            Files.writeString(temporary,"{\"language\":\""+tag+"\"}\n",StandardCharsets.UTF_8);
            Files.move(temporary,path,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);
            selection=tag;reload();
        }catch(IOException invalid){throw new IllegalStateException("Could not save UI language",invalid);}
        finally{if(temporary!=null)try{Files.deleteIfExists(temporary);}catch(IOException ignored){}}
    }
    public synchronized void reload(){
        String tag=selection.equals("system")?match(system):selection;
        Map<String,String> english=new HashMap<>(bundled("en-US"));
        english.putAll(bundled("upstream273-en-US"));
        english.putAll(bundled("upstream280-en-US"));
        english.putAll(override("en-US"));
        Map<String,String> translated=new HashMap<>(bundled(tag));translated.putAll(override(tag));
        // Newly ported source labels are already Chinese. Missing additions
        // in a Chinese pack must retain the source, rather than falling back
        // to their English translation.
        if(tag.startsWith("zh-"))for(String key:english.keySet())
            translated.putIfAbsent(key,key);
        snapshot=new Snapshot(tag,Map.copyOf(english),Map.copyOf(translated));
    }
    public String text(String original){
        if(original==null||original.isEmpty())return original;
        var state=snapshot;
        return state.translated.getOrDefault(original,state.english.getOrDefault(original,original));
    }
    /** Only for HUD declaration labels/values, never arbitrary rendered content. */
    public String hudText(String original){
        String translated=text(original);
        if(original==null||!translated.equals(original))return translated;
        var unit=HUD_UNIT.matcher(original);
        if(unit.matches())return unit.group(1)+text(" "+unit.group(2));
        // Translate fixed UI prefixes, preserving the path or status payload.
        for(String prefix:HUD_PREFIXES){
            if(original.startsWith(prefix))return text(prefix)+original.substring(prefix.length());
        }
        for(String model:HUD_MODELS){
            String prefix=model+" · ";
            if(original.startsWith(prefix)){
                String status=original.substring(prefix.length());
                if(HUD_DOWNLOAD.matcher(status).matches())status=text("下载中 ")+status.substring(4);
                else status=text(status);
                return text(model)+" · "+status;
            }
        }
        if(HUD_CUSTOM.matcher(original).matches())return text("自定义 ")+original.substring(4,original.length()-2)+text(" 种");
        return original;
    }
    public static String match(Locale locale){
        String language=locale.getLanguage();
        if(language.equals("zh")) {
            String country=locale.getCountry(),script=locale.getScript();
            return script.equals("Hant")||(!script.equals("Hans")&&Set.of("TW","HK","MO").contains(country))?"zh-TW":"zh-CN";
        }
        return switch(language){case "ja"->"ja-JP";case "ko"->"ko-KR";case "de"->"de-DE";case "fr"->"fr-FR";
            case "es"->"es-ES";case "pt"->"pt-BR";case "ru"->"ru-RU";case "id","in"->"id-ID";case "vi"->"vi-VN";default->"en-US";};
    }
    private Map<String,String> override(String tag){
        try{return readFile(root.resolve("config/muonium/lang").resolve(tag+".json"));}
        catch(IOException|RuntimeException invalid){return Map.of();}
    }
    private static Map<String,String> bundled(String tag){
        try(var stream=UiLanguage.class.getResourceAsStream("/muonium/lang/"+tag+".json")){
            if(stream==null)return Map.of();
            byte[] bytes=stream.readNBytes(MAX_PACK_BYTES+1);if(bytes.length>MAX_PACK_BYTES)throw new IOException("Language pack too large");
            return parse(new String(bytes,StandardCharsets.UTF_8));
        }catch(IOException|RuntimeException invalid){return Map.of();}
    }
    private static Map<String,String> readFile(Path path)throws IOException{
        SessionMedia.requirePlainRoot(path.getParent());
        if(!Files.exists(path,LinkOption.NOFOLLOW_LINKS))return Map.of();
        if(SessionMedia.isLink(path)||!Files.isRegularFile(path,LinkOption.NOFOLLOW_LINKS)||Files.size(path)>MAX_PACK_BYTES)throw new IOException("Invalid language file");
        try(var input=Files.newInputStream(path,LinkOption.NOFOLLOW_LINKS)){
            byte[] bytes=input.readNBytes(MAX_PACK_BYTES+1);if(bytes.length>MAX_PACK_BYTES)throw new IOException("Language pack too large");
            return parse(new String(bytes,StandardCharsets.UTF_8));
        }
    }
    private static Map<String,String> parse(String text)throws IOException{
        var values=new LinkedHashMap<String,String>();
        try(var reader=new JsonReader(new StringReader(text))){
            reader.setStrictness(Strictness.STRICT);reader.beginObject();
            while(reader.hasNext()){
                String key=reader.nextName();
                if(values.size()>=10000||values.containsKey(key)||reader.peek()!=JsonToken.STRING)throw new IOException("Invalid language entry");
                String value=reader.nextString();
                if(key.length()>8192||value.isBlank()||value.length()>16384)throw new IOException("Invalid language entry");
                values.put(key,value);
            }
            reader.endObject();if(reader.peek()!=JsonToken.END_DOCUMENT)throw new IOException("Trailing language data");
        }
        return values;
    }
}
