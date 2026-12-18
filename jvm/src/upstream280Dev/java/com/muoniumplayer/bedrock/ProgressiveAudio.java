package com.muoniumplayer.bedrock;


import repackage.com.jsyn.data.FloatSample;
import repackage.javazoom.jl.decoder.*;
import java.io.*;
import java.nio.*;
import java.nio.channels.FileChannel;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import java.util.function.BooleanSupplier;

/** Incremental clear-audio decode into owned, session-only PCM work files.
 * Original SoundFile/DSP consumes the sample; the audio thread never waits on HTTP. */
public final class ProgressiveAudio {
    /** A known HTTP rejection cannot be repaired by downloading the same URL again. */
    public static final class SourceHttpException extends RuntimeException {
        public final int status;
        SourceHttpException(int status){super("Audio server HTTP "+status);this.status=status;}
    }
    static final Set<AutoCloseable> transports=ConcurrentHashMap.newKeySet();
    private static final Map<String, Sample> pending=new ConcurrentHashMap<>();
    private ProgressiveAudio() {}
    public static File prepare(String url) {
        return prepare(url, () -> Thread.currentThread().isInterrupted());
    }
    public static File prepare(String url, BooleanSupplier cancelled) {
        return prepare(url,cancelled,null,false);
    }
    public static File prepare(String url,BooleanSupplier cancelled,String retentionKey,boolean downloadAll) {
        return prepare(url,cancelled,retentionKey,downloadAll,0,null);
    }
    public static File prepare(String url,BooleanSupplier cancelled,String retentionKey,boolean downloadAll,long duration,String videoId) {
        return prepare(url,cancelled,retentionKey,downloadAll,duration,videoId,null);
    }
    public static File prepare(String url,BooleanSupplier cancelled,String retentionKey,boolean downloadAll,long duration,String videoId,String playAuth) {
        InputStream stream=null;Sample sample=null;AudioRanges remote=null;FrameSource source=null;
        long began=System.nanoTime();String stage="transport";
        try {
            if(url==null||!url.matches("(?i)^https?://.*"))return null;
            if(cancelled.getAsBoolean())throw new java.util.concurrent.CancellationException();
            remote=videoId==null?new AudioRanges(url,cancelled):new AudioRanges(url,new InterruptibleInput(com.muoniumplayer.core.ncm.music.YouTubeMusicService.openProgressiveStream(videoId,url)),cancelled);stream=remote.initial;
            stage="container";
            int length=(int)remote.length;
            var sniff=new BufferedInputStream(stream,32768);stream=sniff;sniff.mark(64);
            byte[] prefix=sniff.readNBytes(42);sniff.reset();
            if(prefix.length>=10&&prefix[0]=='I'&&prefix[1]=='D'&&prefix[2]=='3') {
                int tag=0;for(int i=6;i<10;i++){if((prefix[i]&128)!=0)throw new IOException("Invalid ID3 size");tag=(tag<<7)|(prefix[i]&127);}
                long skip=10L+tag+((prefix[5]&16)!=0?10:0);if(skip>1024*1024||remote.length>=0&&skip>=remote.length)throw new IOException("Excessive ID3 metadata");
                sniff.skipNBytes(skip);sniff.mark(64);prefix=sniff.readNBytes(42);sniff.reset();if(length>0)length-=skip;
            }
            byte[] head=Arrays.copyOf(prefix,Math.min(4,prefix.length));
            if(Arrays.equals(head,new byte[]{'f','L','a','C'}))source=new FlacSource(sniff);
            else if(head.length==4&&(head[0]&255)==255&&(head[1]&246)==240)source=new StreamingFormats.Adts(sniff,duration);
            else if(prefix.length>=8&&StreamingFormats.word(prefix,4).equals("ftyp"))source=new StreamingMp4(remote,sniff,duration,playAuth);
            else if(head.length==4&&StreamingFormats.word(head,0).equals("RIFF"))source=new StreamingFormats.Wav(sniff);
            else if(head.length==4&&StreamingFormats.word(head,0).equals("OggS"))source=new StreamingFormats.Vorbis(sniff,duration);
            else if(head.length==4&&((head[0]=='I'&&head[1]=='D'&&head[2]=='3')
                ||(head[0]==(byte)255&&(head[1]&224)==224)))source=new Mp3Source(sniff,length,duration);
            else {stream.close();remote.close();return null;}
            if(source.frames()<=source.rate()||(long)source.frames()*source.channels()>Integer.MAX_VALUE/8L){source.close();stream.close();remote.close();return null;}
            byte[] flacHeader=null;
            if(source instanceof FlacSource){
                if(prefix.length!=42||(prefix[4]&127)!=0||prefix[5]!=0||prefix[6]!=0||prefix[7]!=34)throw new IOException("Invalid FLAC metadata");
                flacHeader=prefix.clone();flacHeader[4]=(byte)128;
            }
            stage="prebuffer";sample=new Sample(source,remote,flacHeader,retentionKey,downloadAll);
            stream=null;sample.start();sample.awaitReady(cancelled);remote.prepared();
            pending.put(sample.token.getAbsolutePath(),sample);
            System.out.println("PROGRESSIVE_AUDIO ready codec="+source.codec()+" transport="+(videoId==null?"http":"youtube-windows")+" storage=session-only prebufferMs=1000 elapsedMs="+(System.nanoTime()-began)/1_000_000);
            return sample.token;
        } catch(Exception e) {
            if(sample!=null)sample.cleanUp();
            else if(source!=null)try{source.close();}catch(IOException ignored){}
            if(stream!=null)try{stream.close();}catch(IOException ignored){}
            if(remote!=null)remote.close();
            if(cancelled.getAsBoolean()||Thread.currentThread().isInterrupted())throw new java.util.concurrent.CancellationException("Progressive audio cancelled");
            if(e instanceof AudioRanges.HttpFailure http) {
                System.out.println("PROGRESSIVE_AUDIO rejected stage="+stage+" httpStatus="+http.status+" action=stop-duplicate-download");
                throw new SourceHttpException(http.status);
            }
            // Safe fallback happens before SoundFile owns any sample. No signed URL.
            System.out.println("PROGRESSIVE_AUDIO fallback reason="+e.getClass().getSimpleName()+" stage="+stage+" httpStatus="+(e instanceof AudioRanges.HttpFailure http?http.status:0)+" elapsedMs="+(System.nanoTime()-began)/1_000_000);
            return null;
        }
    }
    public static FloatSample claim(File file) {
        Sample sample=file==null?null:pending.get(file.getAbsolutePath());
        return sample!=null&&sample.claimed.compareAndSet(false,true)?sample:null;
    }
    static File prepareSource(FrameSource source,BooleanSupplier cancelled,String retentionKey,boolean downloadAll)throws Exception {
        AudioRanges remote=new AudioRanges("https://www.youtube.com/",InputStream.nullInputStream(),cancelled);
        Sample sample=null;
        try {
            sample=new Sample(source,remote,null,retentionKey,downloadAll);sample.start();sample.awaitReady(cancelled);remote.prepared();
            pending.put(sample.token.getAbsolutePath(),sample);
            System.out.println("PROGRESSIVE_AUDIO ready codec=pcm transport=official-page storage=session-only");return sample.token;
        }catch(Exception failure){if(sample!=null)sample.cleanUp();else{remote.close();source.close();}throw failure;}
    }
    public static boolean isProgressive(File file) {return file!=null&&pending.containsKey(file.getAbsolutePath());}
    public static float[] loudness(File file) {
        Sample s=file==null?null:pending.get(file.getAbsolutePath());
        return s==null||s.closed?null:s.loudness.measurement();
    }
    public static File analysisFile(File file) {
        Sample s=file==null?null:pending.get(file.getAbsolutePath());
        return s==null?file:s.eof&&s.contiguous()&&s.failure==null&&!s.closed?s.pcm.toFile():null;
    }
    /** Reversible completion of the existing decoder, never a second transfer. */
    public static boolean completeForAnalysis(File file,boolean enabled,long maxBytes) {
        Sample s=file==null?null:pending.get(file.getAbsolutePath());
        if(s==null||s.closed)return false;
        boolean desired=enabled && 44L+(long)s.getNumFrames()*s.channels*4<=maxBytes;
        if(s.analysisAll==desired)return desired;
        s.analysisAll=desired;
        synchronized(s.changed){s.changed.notifyAll();}
        return s.analysisAll;
    }
    /** Give an explicit stem request its own bounded read-ahead, independent of Automix. */
    public static boolean requestStemSource(File file, boolean enabled, long maxBytes) {
        Sample sample = file == null ? null : pending.get(file.getAbsolutePath());
        if (sample == null || sample.closed) return false;
        boolean requested = enabled && !sample.eof && sample.failure == null
                && 44L + (long) sample.getNumFrames() * sample.channels * 4 <= maxBytes;
        if (sample.stemDownload != requested) {
            sample.stemDownload = requested;
            synchronized (sample.changed) {
                sample.changed.notifyAll();
            }
        }
        return requested;
    }

    public static boolean stemSourcePending(File file) {
        Sample sample = file == null ? null : pending.get(file.getAbsolutePath());
        return sample != null && sample.stemDownload && !sample.closed && !sample.eof && sample.failure == null;
    }

    public static void discard(File file) {if(file!=null){Sample s=pending.remove(file.getAbsolutePath());if(s!=null)s.cleanUp();}}
    public static void closePending() {for(AutoCloseable transport:transports)try{transport.close();}catch(Exception ignored){}for(Sample s:pending.values())s.cleanUp();pending.clear();}
    // 0 ready, 1 buffering, 2 ended, 3 failed. Called by the original playback
    // supervisor, not the shared JSyn synthesis callback.
    public static int state(File file,float millis) {
        Sample s=file==null?null:pending.get(file.getAbsolutePath());
        if(s==null)return 0;
        if(s.closed||s.failure!=null)return 3;
        long index=Math.max(0,(long)(millis*s.rate/1000)*s.channels);
        long end=(long)s.getNumFrames()*s.channels;
        s.requested=Math.min(index,end-1);
        if(index>=end){
            if(s.source instanceof PositionedSource positioned&&s.available(end-1)==0)positioned.request((end-1)/s.channels);
            return s.available(end-1)>0?2:1;
        }
        long ahead=s.available(index);
        // Keep fast initial playback. After a sequential stream underruns,
        // refill a useful reserve instead of oscillating at one second.
        // Browser-positioned sources retain their existing seek handshake.
        int recoveryMs=s.source instanceof PositionedSource?1000:3000;
        long threshold=(long)s.rate*s.channels*(s.buffering?recoveryMs:350)/1000;
        threshold=Math.min(threshold,(long)s.getNumFrames()*s.channels-index);
        if(s.source instanceof PositionedSource positioned&&ahead<threshold)positioned.request(index/s.channels);
        boolean waiting=ahead<threshold;
        if(waiting!=s.buffering){
            if(waiting)s.bufferingSince=System.nanoTime();
            System.out.println("PROGRESSIVE_BUFFER state="+(waiting?"waiting":"resumed")
                +" positionMs="+(index*1000/s.rate/s.channels)+" aheadMs="+(ahead*1000/s.rate/s.channels)
                +" waitMs="+(waiting?0:(System.nanoTime()-s.bufferingSince)/1_000_000));
        }
        s.buffering=waiting;
        return s.buffering?1:0;
    }
    public static float durationMillis(File file) {
        Sample s=file==null?null:pending.get(file.getAbsolutePath());
        return s==null?0:s.getNumFrames()*1000f/s.rate;
    }
    /** Bounded diagnostics: no source URL, path, credentials or remote message. */
    public static String failureKind(File file) {
        Sample s=file==null?null:pending.get(file.getAbsolutePath());
        return s==null?"unavailable":s.closed?"closed":s.failure==null?"unknown":s.failure.getClass().getSimpleName();
    }

    interface FrameSource extends AutoCloseable {
        int frames();int channels();int rate();String codec();float[] next()throws Exception;
        default boolean exact(){return false;}
        void close()throws IOException;
    }
    interface PositionedSource extends FrameSource {
        long position();void request(long frame);boolean seekPending();
    }
    static final class Mp3Source implements FrameSource {
        final Bitstream bits;final Decoder decoder=new Decoder();Header header;
        final int frames,channels,rate,samplesPerFrame;float[] first;
        Mp3Source(InputStream input,int length)throws Exception {
            this(input,length,0);
        }
        Mp3Source(InputStream input,int length,long duration)throws Exception {
            bits=new Bitstream(input);header=bits.readFrame();
            if(header==null||header.layer()!=3||length<=0&&duration<=0)throw new IOException("MP3 length unavailable");
            var b=(SampleBuffer)decoder.decodeFrame(header,bits);
            channels=b.getChannelCount();rate=b.getSampleFrequency();
            samplesPerFrame=header.version()==Header.MPEG1?1152:576;
            frames=length>0?Math.multiplyExact(header.maxNumberOfFrames(length),samplesPerFrame):StreamingFormats.durationFrames(duration,rate);
            first=convert(b);bits.closeFrame();
        }
        float[] convert(SampleBuffer b){
            // A range starts without the preceding Layer III bit reservoir.
            // JLayer emits zero samples until it is primed; that encoded frame
            // still occupies its exact place on the timeline during preroll.
            float[] f=new float[samplesPerFrame*channels];
            if(b.getBufferLength()!=0&&b.getBufferLength()!=f.length)throw new IllegalStateException("MP3 frame layout changed");
            for(int i=0;i<b.getBufferLength();i++)f[i]=b.getBuffer()[i]/32768f;return f;
        }
        public float[] next()throws Exception {if(first!=null){float[] f=first;first=null;return f;}
            header=bits.readFrame();if(header==null)return null;var b=(SampleBuffer)decoder.decodeFrame(header,bits);bits.closeFrame();
            if(b.getChannelCount()!=channels||b.getSampleFrequency()!=rate)throw new IOException("MP3 layout changed");return convert(b);}
        public int frames(){return frames;}public int channels(){return channels;}public int rate(){return rate;}public String codec(){return "mp3";}
        public void close()throws IOException {try{bits.close();}catch(BitstreamException e){throw new IOException(e);}}
    }
    static final class FlacSource implements FrameSource {
        final InputStream input;final repackage.org.kc7bfi.jflac.FLACDecoder decoder;
        final repackage.org.kc7bfi.jflac.metadata.StreamInfo info;long position;boolean corrupt;
        FlacSource(InputStream in)throws IOException {input=in;decoder=new repackage.org.kc7bfi.jflac.FLACDecoder(in);
            decoder.addFrameListener(new repackage.org.kc7bfi.jflac.FrameListener(){
                public void processMetadata(repackage.org.kc7bfi.jflac.metadata.Metadata m){}
                public void processFrame(repackage.org.kc7bfi.jflac.frame.Frame f){}
                public void processError(String message){if(message.startsWith("CRC Error:"))corrupt=true;}
            });
            info=decoder.readStreamInfo();decoder.readMetadata(info);
            if(info.getChannels()<1||info.getChannels()>2||info.getBitsPerSample()<8||info.getBitsPerSample()>24||info.getTotalSamples()>Integer.MAX_VALUE)
                throw new IOException("Unsupported FLAC layout");}
        public float[] next()throws IOException {var frame=decoder.readNextFrame();if(frame==null)return null;
            if(corrupt||frame.header.sampleNumber<0||frame.header.sampleNumber+frame.header.blockSize>info.getTotalSamples()
                ||frame.header.channels!=channels()||frame.header.sampleRate!=rate())throw new IOException("Invalid FLAC frame");
            position=frame.header.sampleNumber;int n=frame.header.blockSize;var data=decoder.getChannelData();float[] out=new float[n*channels()];
            double scale=Math.scalb(1.0,1-info.getBitsPerSample());
            for(int i=0;i<n;i++)for(int c=0;c<channels();c++)out[i*channels()+c]=(float)(data[c].getOutput()[i]*scale);return out;}
        public int frames(){return (int)info.getTotalSamples();}public int channels(){return info.getChannels();}public int rate(){return info.getSampleRate();}public String codec(){return "flac";}
        public boolean exact(){return true;}
        public void close()throws IOException {input.close();}
    }

    private static final class Sample extends FloatSample {
        final File token;final Path pcm;final FrameSource source;final int rate,channels;
        final String retentionKey;final boolean downloadAll;
        final AudioRanges remote;final AudioSeek seek;final FileChannel output,input;
        final com.muoniumplayer.core.ncm.music.StreamingTrackLoudness loudness;
        volatile boolean closed,eof,buffering,rangeUnsupported,analysisAll,stemDownload;volatile Throwable failure;
        final java.util.concurrent.atomic.AtomicBoolean claimed=new java.util.concurrent.atomic.AtomicBoolean();
        volatile long written,requested;long bufferingSince;volatile long[][] spans=new long[0][];
        final Object changed=new Object();Thread worker,seeker;volatile FrameSource seekingSource;
        long cacheOffset=-1;final ByteBuffer cache=ByteBuffer.allocate(16384).order(ByteOrder.LITTLE_ENDIAN);
        Sample(FrameSource source,AudioRanges remote,byte[] header,String retentionKey,boolean downloadAll)throws IOException {
            this.retentionKey=retentionKey;this.downloadAll=downloadAll;
            this.source=source;this.remote=remote;this.seek=new AudioSeek(remote,header,source);channels=source.channels();rate=source.rate();
            loudness=new com.muoniumplayer.core.ncm.music.StreamingTrackLoudness(rate,channels);
            numFrames=source.frames();maxFrames=numFrames;channelsPerFrame=channels;setFrameRate(rate);
            Path base=SessionMedia.directory().toPath();token=Files.createTempFile(base,"progressive-","."+source.codec()).toFile();
            Files.write(token.toPath(),new byte[]{(byte)255,(byte)251,(byte)144,0});pcm=Path.of(token.getAbsolutePath()+".pcm.wav");
            FileChannel writer=null;
            try{writer=FileChannel.open(pcm,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE);input=FileChannel.open(pcm,StandardOpenOption.READ);output=writer;}
            catch(IOException e){if(writer!=null)writer.close();Files.deleteIfExists(pcm);Files.deleteIfExists(token.toPath());throw e;}
            cache.limit(0);
        }
        void start(){worker=new Thread(this::decode,"Muonium-progressive-audio");worker.setDaemon(true);worker.start();
            seeker=new Thread(this::seekLoop,"Muonium-stream-seek");seeker.setDaemon(true);seeker.start();}
        void awaitReady(BooleanSupplier cancelled)throws Exception {
            long deadline=System.nanoTime()+20_000_000_000L;
            synchronized(changed){while(!closed&&failure==null&&!eof&&written<(long)rate*channels){
                if(cancelled.getAsBoolean()||Thread.currentThread().isInterrupted())throw new InterruptedException();
                if(System.nanoTime()>deadline)throw new IOException("Initial audio buffer timed out");changed.wait(50);
            }}
            if(failure!=null||written==0)throw new IOException("Audio did not decode",failure);
        }
        long available(long index){for(long[] span:spans)if(index>=span[0]&&index<span[1])return span[1]-index;return 0;}
        boolean contiguous(){return spans.length==1&&spans[0][0]==0&&spans[0][1]>=(long)numFrames*channels;}
        synchronized void store(long start,float[] data)throws IOException {
            if(closed)return;long end=start+data.length;
            if(start<0||end>(long)numFrames*channels+rate*channels)throw new IOException("Audio length exceeded encoded bound");
            ByteBuffer block=ByteBuffer.allocate(data.length*4).order(ByteOrder.LITTLE_ENDIAN);for(float f:data)block.putFloat(f);block.flip();
            long offset=44+start*4;while(block.hasRemaining())offset+=output.write(block,offset);
            var list=new ArrayList<long[]>();boolean inserted=false;
            for(long[] span:spans){if(span[1]<start)list.add(span);else if(end<span[0]){if(!inserted){list.add(new long[]{start,end});inserted=true;}list.add(span);}else{start=Math.min(start,span[0]);end=Math.max(end,span[1]);}}
            if(!inserted)list.add(new long[]{start,end});spans=list.toArray(long[][]::new);
        }
        void decode(){try{float[] data;
            // STREAMINFO is exact. Once every FLAC sample exists, an extra
            // frame/HTTP read can only wait for irrelevant trailing bytes.
            // MP3 length is estimated and must still be resolved by real EOF.
            while(!closed&&(!source.exact()||written<(long)source.frames()*channels)){
                data=source.next();
                if(data==null){
                    if(!(source instanceof PositionedSource positioned))break;
                    // Sparse browser sources remain seekable after EOF. Keep
                    // their owner alive until the deck closes or seeks again.
                    if(written>rate*channels)numFrames=(int)(written/channels);
                    writeHeader();if(retentionKey!=null&&contiguous()){output.force(false);PlaybackFiles.global().retain(retentionKey,pcm.toFile());}
                    eof=true;synchronized(changed){changed.notifyAll();while(!closed&&!positioned.seekPending())changed.wait(50);}
                    if(closed)break;eof=false;continue;
                }
                if(source instanceof FlacSource flac && flac.position!=written/channels)throw new IOException("Discontinuous FLAC frames");
                long at=source instanceof PositionedSource positioned?positioned.position()*channels:written;
                loudness.accept(data);store(at,data);written=at+data.length;
                synchronized(changed){changed.notifyAll();while(!closed&&!analysisAll&&!stemDownload&&(!(source instanceof PositionedSource p)||!p.seekPending())&&((!downloadAll&&written-requested>(long)rate*channels*12)
                    ||(!rangeUnsupported&&requested-written>(long)rate*channels*2)))changed.wait(100);}}
            if(!closed&&(source.exact() ? written!=(long)numFrames*channels
                    : source instanceof Mp3Source&&written+2L*rate*channels<(long)numFrames*channels))
                throw new EOFException("Audio ended before its encoded length");
            // MPEG headers only estimate a CBR/VBR duration; final sequential
            // decode provides the exact frame count, never a sparse seek.
            if(!closed){numFrames=(int)(written/channels);writeHeader();
                if(retentionKey!=null&&contiguous()){output.force(false);PlaybackFiles.global().retain(retentionKey,pcm.toFile());}
            }
        }catch(Throwable e){if(!closed)failure=e;}
        finally{eof=true;try{source.close();}catch(Exception ignored){}synchronized(changed){changed.notifyAll();}}}
        private void writeHeader()throws IOException {
            long length=(long)numFrames*channels*4;
            ByteBuffer h=ByteBuffer.allocate(44).order(ByteOrder.LITTLE_ENDIAN);
            h.put(new byte[]{'R','I','F','F'}).putInt((int)(36+length)).put(new byte[]{'W','A','V','E','f','m','t',' '}).putInt(16)
                .putShort((short)3).putShort((short)channels).putInt(rate).putInt(rate*channels*4).putShort((short)(channels*4)).putShort((short)32)
                .put(new byte[]{'d','a','t','a'}).putInt((int)length).flip();
            long offset=0;while(h.hasRemaining())offset+=output.write(h,offset);
        }
        void seekLoop(){if(source instanceof PositionedSource)return;while(!closed){try{
            long target=requested/channels;
            if(rangeUnsupported||requested>=(long)numFrames*channels||available(requested)>=Math.min((long)rate*channels,(long)numFrames*channels-requested)||target<written/channels+rate*2L){Thread.sleep(40);continue;}
            var located=seek.open(target);seekingSource=located.source();
            try{float[] data=located.first();long at=located.frame();
                while(!closed&&data!=null&&at<target+rate*4L){
                    if(Math.abs(requested/channels-target)>rate*2L)break;
                    if(at+data.length/channels>target)store(at*channels,data);
                    at+=data.length/channels;data=seekingSource.next();
                }
            }finally{seekingSource.close();seekingSource=null;}
        }catch(AudioRanges.Unsupported unsupported){rangeUnsupported=true;System.out.println("PROGRESSIVE_AUDIO seek=sequential range=unsupported");}
        catch(InterruptedException e){break;}
        catch(Throwable e){if(!closed){failure=e;System.out.println("PROGRESSIVE_AUDIO seek=rejected reason="+e.getClass().getSimpleName());}break;}}}
        @Override public double readDouble(int index){
            if(closed||index<0||index>=(long)numFrames*channels)return 0;
            try{long ready=available(index);if(ready==0){requested=index;return 0;}
                long position=44+(long)index*4;
                if(cacheOffset<0||position<cacheOffset||position+4>cacheOffset+cache.limit()){
                    cache.clear();cache.limit((int)Math.min(cache.capacity(),ready*4));int read=input.read(cache,position);cache.flip();cacheOffset=position;if(read<4)return 0;}
                return cache.getFloat((int)(position-cacheOffset));
            }catch(Exception e){if(!closed&&failure==null)failure=e;return 0;}
        }
        @Override public void read(int startFrame,float[] data,int startIndex,int frames){for(int i=0;i<frames*channels;i++)data[startIndex+i]=(float)readDouble(startFrame*channels+i);}
        @Override public void allocate(int f,int c){}
        @Override public boolean isIndexOverflow(int index){return index<0||index>=(long)numFrames*channels;}
        @Override public synchronized void cleanUp(){if(closed)return;closed=true;pending.remove(token.getAbsolutePath(),this);
            synchronized(changed){changed.notifyAll();}remote.close();try{source.close();}catch(Exception ignored){}
            if(worker!=null)worker.interrupt();if(seeker!=null)seeker.interrupt();
            try{output.close();}catch(Exception ignored){}try{input.close();}catch(Exception ignored){}
            try{Files.deleteIfExists(pcm);}catch(IOException ignored){}token.delete();
        }
    }
    /** The upstream YouTube window fetcher honours interruption. close() must
     * also stop a request which is currently obtaining its first window. */
    static final class InterruptibleInput extends FilterInputStream {
        volatile boolean stopped;volatile Thread reader;
        InterruptibleInput(InputStream in){super(in);}
        public int read()throws IOException{byte[] b=new byte[1];return read(b,0,1)<0?-1:b[0]&255;}
        public int read(byte[] b,int o,int n)throws IOException {
            if(stopped)throw new InterruptedIOException("Audio released");reader=Thread.currentThread();
            try{int count=in.read(b,o,n);if(stopped)throw new InterruptedIOException("Audio released");return count;}finally{reader=null;}
        }
        public void close()throws IOException {stopped=true;Thread t=reader;if(t!=null&&t!=Thread.currentThread())t.interrupt();in.close();}
    }
}
