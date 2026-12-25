import android.app.ActivityManager;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.content.pm.Signature;
import android.hardware.usb.UsbConfiguration;
import android.hardware.usb.UsbDevice;
import android.hardware.usb.UsbInterface;
import android.os.Build;
import android.os.Bundle;
import android.os.IBinder;
import android.os.UserHandle;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.security.MessageDigest;
import java.util.Locale;

/**
 * One-shot ADB shell utility for the official RTL8153 app on Android TV 14.
 * No APK install, native driver changes, USB claims or network operations.
 * Android checks the caller's MANAGE_USB permission in UsbService.
 */
public final class RtlUsb {
    private static final String APP = "cz.codex.rtl8153diagnostic";
    private static final String CERT = "1bbaafe729cb2b0a38f552c35ff18fd40d312d6da4251ce943eec577228f5c7e";
    private static final int USER = 0;
    private static final int SHELL = 2000;
    private static final String PM = "android.content.pm.IPackageManager";
    private static final String USB = "android.hardware.usb.IUsbManager";

    private static void require(boolean ok, String reason) {
        if (!ok) throw new IllegalStateException(reason);
    }

    private static Object service(String name, String iface) throws Exception {
        IBinder binder = (IBinder) Class.forName("android.os.ServiceManager")
                .getMethod("getService", String.class).invoke(null, name);
        require(binder != null, "Missing Android service: " + name);
        return Class.forName(iface + "$Stub").getMethod("asInterface", IBinder.class)
                .invoke(null, binder);
    }

    private static int checkApp(Object pm) throws Exception {
        Class<?> api = Class.forName(PM);
        PackageInfo info = (PackageInfo) api.getMethod("getPackageInfo",
                String.class, long.class, int.class).invoke(pm, APP,
                (long) PackageManager.GET_SIGNING_CERTIFICATES, USER);
        require(info != null && APP.equals(info.packageName) && info.applicationInfo != null
                && info.signingInfo != null, "Install the official RTL8153 APK for user 0 first.");
        Signature[] signers = info.signingInfo.getApkContentsSigners();
        require(signers != null && signers.length == 1, "Unexpected APK signers.");
        StringBuilder fingerprint = new StringBuilder();
        for (byte b : MessageDigest.getInstance("SHA-256").digest(signers[0].toByteArray())) {
            fingerprint.append(String.format(Locale.ROOT, "%02x", b & 255));
        }
        require(CERT.equals(fingerprint.toString()), "APK signer does not match the GitHub release.");
        int uid = info.applicationInfo.uid;
        require(uid >= 10000 && uid <= 19999, "Expected an ordinary app UID under user 0.");
        String[] names = (String[]) api.getMethod("getPackagesForUid", int.class).invoke(pm, uid);
        require(names != null && names.length == 1 && APP.equals(names[0]), "Unexpected or shared UID.");
        System.out.println("App: " + APP + " " + info.versionName + ", UID " + uid + ", signer OK");
        return uid;
    }

    private static boolean hasEcm(UsbDevice d) {
        for (int c = 0; c < d.getConfigurationCount(); c++) {
            UsbConfiguration config = d.getConfiguration(c);
            boolean control = false, data = false;
            for (int i = 0; i < config.getInterfaceCount(); i++) {
                UsbInterface intf = config.getInterface(i);
                control |= intf.getInterfaceClass() == 2 && intf.getInterfaceSubclass() == 6;
                data |= intf.getInterfaceClass() == 10;
            }
            if (control && data) return true;
        }
        return false;
    }

    private static UsbDevice findAdapter(Object usb) throws Exception {
        Bundle devices = new Bundle();
        Class.forName(USB).getMethod("getDeviceList", Bundle.class).invoke(usb, devices);
        UsbDevice match = null;
        for (String key : devices.keySet()) {
            UsbDevice d = devices.getParcelable(key, UsbDevice.class);
            if (d == null || d.getVendorId() != 0x0bda || d.getProductId() != 0x8153) continue;
            require(match == null, "Multiple RTL8153 devices connected. Leave only one attached.");
            match = d;
        }
        require(match != null, "No USB adapter with ID 0bda:8153 found.");
        require(hasEcm(match), "Adapter does not advertise a CDC ECM configuration.");
        System.out.println("USB: RTL8153 0bda:8153, CDC ECM supported, " + match.getDeviceName());
        return match;
    }

    private static void run(String[] args) throws Exception {
        String mode = args.length == 0 ? "check" : args[0];
        require(args.length <= 1 && ("check".equals(mode) || "grant".equals(mode) || "deny".equals(mode)),
                "Usage: RtlUsb [check|grant|deny]");
        require(android.os.Process.myUid() == SHELL, "Run from an ordinary ADB shell (UID 2000).");
        require(Build.VERSION.SDK_INT == 34, "This helper targets Android 14 (SDK 34) only.");
        int currentUser = (int) ActivityManager.class.getMethod("getCurrentUser").invoke(null);
        require(currentUser == USER, "Select the TV owner profile (Android user 0).");
        System.out.println("Android 14, shell UID 2000, user 0");
        int uid = checkApp(service("package", PM));
        Object usb = service("usb", USB);
        UsbDevice d = findAdapter(usb);
        Class<?> api = Class.forName(USB);
        // This read-only call and the setter both require MANAGE_USB. USB defaults
        // are separate from device access. Do not select or clear a default app.
        api.getMethod("hasDefaults", String.class, int.class).invoke(usb, APP, USER);
        Method set = api.getMethod("setDevicePersistentPermission", UsbDevice.class,
                int.class, UserHandle.class, boolean.class);
        System.out.println("MANAGE_USB check passed. Persistent permission API present.");
        if ("check".equals(mode)) {
            System.out.println("Read-only check complete. No permissions changed.");
            return;
        }
        boolean grant = "grant".equals(mode);
        System.out.println("Requesting persistent " + (grant ? "ALLOW" : "DENY") + " for this UID and adapter.");
        set.invoke(usb, d, uid, UserHandle.getUserHandleForUid(uid), grant);
        System.out.println("Persistent request accepted by Android. Inspect dumpsys usb for UID " + uid + ".");
        System.out.println("Verify again after USB reconnection, before approving any prompt.");
    }

    public static void main(String[] args) {
        try {
            run(args);
        } catch (Exception e) {
            Throwable reason = e instanceof InvocationTargetException ? e.getCause() : e;
            System.err.println("ERROR: " + reason);
            System.exit(1);
        }
    }
}
