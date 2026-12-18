package com.muoniumplayer.bedrock;


import com.muoniumplayer.core.ncm.music.acoustics.SpeakerState;

/** Session-only client sound origin. No world writes or cross-world persistence. */
public final class WorldSpeaker {
    private static final java.util.concurrent.atomic.AtomicBoolean REQUEST=new java.util.concurrent.atomic.AtomicBoolean();
    public static void requestToggle(){REQUEST.set(true);}
    static boolean consumeToggle(){return REQUEST.getAndSet(false);}
    private WorldFrame world;
    private SpeakerState anchor;
    private boolean enabled;
    private boolean placedFromPanel;

    void update(WorldFrame next,boolean allow) {
        update(next, allow, false);
    }

    void update(WorldFrame next, boolean legacyAllowed, boolean panelAllowed) {
        if (!(placedFromPanel ? panelAllowed : legacyAllowed) || next == null || world == null
                || next.epoch() != world.epoch() || next.dimension() != world.dimension()) {
            anchor = null;
            placedFromPanel = false;
        }
        world = next;
        enabled = legacyAllowed || panelAllowed;
    }
    SpeakerState anchor(){return anchor;}

    boolean toggle(EnvironmentFrame environment) {
        return place(environment, true);
    }

    boolean place(EnvironmentFrame environment) {
        return place(environment, false);
    }

    boolean remove() {
        if (anchor == null) return false;
        anchor = null;
        placedFromPanel = false;
        System.out.println("BEDROCK_SPEAKER removed");
        return true;
    }

    private boolean place(EnvironmentFrame environment, boolean toggle) {
        if(!enabled||world==null||environment==null||environment.epoch!=world.epoch()
                ||environment.dimension!=world.dimension())return false;
        // Raycast current camera against an owned, slightly older voxel cube.
        var hit=EnvironmentGeometry.cast(environment,world.eyeX(),world.eyeY(),world.eyeZ(),
            world.lookX(),world.lookY(),world.lookZ(),6);
        if(hit==null)return false;
        if(toggle&&anchor!=null&&Math.pow(hit.x()-anchor.x(),2)+Math.pow(hit.y()-anchor.y(),2)
                +Math.pow(hit.z()-anchor.z(),2)<6.25) {
            return remove();
        }
        double x=hit.x()+(hit.axis()==0?hit.sign()*.5:0);
        double y=hit.y()+(hit.axis()==1?hit.sign()*.5:0);
        double z=hit.z()+(hit.axis()==2?hit.sign()*.5:0);
        int cell=environment.cell((int)Math.floor(x),(int)Math.floor(y),(int)Math.floor(z));
        if(cell==255||cell>=1&&cell<=7||cell==10)return false;
        SpeakerState placed=SpeakerState.place(x,y,z,Integer.toString(world.dimension()));
        if(placed==null)return false;
        anchor=placed;
        placedFromPanel = !toggle;
        System.out.println("BEDROCK_SPEAKER placed session-only");return true;
    }
}
