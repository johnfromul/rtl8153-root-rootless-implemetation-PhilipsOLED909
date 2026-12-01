package cz.codex.rtl8153diagnostic;

import java.io.IOException;

/**
 * JNI entry points for the released libecmfast binaries.
 * The package and class names are part of their native symbol names.
 */
public final class NativeBridge {
    static { System.loadLibrary("ecmfast"); }
    private NativeBridge() {}
    public static native long create(int usb,int tun,int in,int out,byte[]mac,int ip,int prefix,int gateway) throws IOException;
    public static native String run(long handle,Object owner);
    public static native void stop(long handle);
    public static native boolean send(long handle,byte[]frame);
    public static native long[] stats(long handle);
    public static native void release(long handle);
}
