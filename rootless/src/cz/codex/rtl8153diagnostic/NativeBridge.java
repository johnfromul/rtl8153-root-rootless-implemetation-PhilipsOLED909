package cz.codex.rtl8153diagnostic;

import java.io.IOException;

/** Bounded native USB/TUN data plane; control/configuration remains in Java. */
public final class NativeBridge {
    static { System.loadLibrary("ecmfast"); }
    private NativeBridge() {}
    public static native long create(int usb,int tun,int in,int out,byte[]mac,int ip,int prefix,int gateway) throws IOException;
    public static native String run(long handle,EthernetVpnService owner);
    public static native void stop(long handle);
    public static native boolean send(long handle,byte[]frame);
    public static native long[] stats(long handle);
    /** Feature bits; 1 = TUN/LAN address translation. Absent from the 0.6.1 native library. */
    public static native int features();
    /** Address assigned to tun0; translated to/from the LAN address. Call before run(). */
    public static native void setTunAddress(long handle,int tunIp);
    /** True when the loaded native library can translate the TUN address. */
    public static boolean translatesTunAddress(){try{return (features()&1)!=0;}catch(UnsatisfiedLinkError e){return false;}}
    public static native void release(long handle);
}
