using System;
using System.Reflection;
using System.Runtime.InteropServices;

// Invoke only the owned window factory. No account, system-media enumeration,
// publication, playback command or real game window is accessed.
internal static class SmtcWindowLifecycle {
    [DllImport("user32.dll")] private static extern bool DestroyWindow(IntPtr window);
    [DllImport("user32.dll")] private static extern bool IsWindowVisible(IntPtr window);
    [DllImport("user32.dll")] private static extern IntPtr GetForegroundWindow();
    public static int Main(string[] args) {
        var type=Assembly.LoadFrom(args[0]).GetType("SmtcWatcher+Publisher",true);
        var create=type.GetMethod("CreateMessageWindow",BindingFlags.Static|BindingFlags.NonPublic);
        var foreground=GetForegroundWindow();
        for(int i=0;i<4;i++) {
            IntPtr window=(IntPtr)create.Invoke(null,null);
            if(window==IntPtr.Zero) {Console.Error.WriteLine("FAIL: SMTC window recreation " + i + " returned zero");return 1;}
            if(i==3){GC.Collect();GC.WaitForPendingFinalizers();GC.Collect();}
            if(!IsWindowVisible(window)) {Console.Error.WriteLine("FAIL: owned SMTC window unavailable");return 1;}
            if(GetForegroundWindow()!=foreground) {Console.Error.WriteLine("FAIL: SMTC stole focus");return 1;}
            if(!DestroyWindow(window)) {Console.Error.WriteLine("FAIL: owned window cleanup");return 1;}
        }
        Console.WriteLine("SMTC_WINDOW_LIFECYCLE recreations=4 forcedGC=true focusPreserved=true mediaPublication=false passed");
        return 0;
    }
}
