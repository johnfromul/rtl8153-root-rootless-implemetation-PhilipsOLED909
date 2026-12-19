package cz.codex.rtl8153diagnostic;
import android.content.*;
import android.content.pm.PackageManager;
import android.util.Log;
public final class RecoveryReceiver extends BroadcastReceiver {
    static final String USB_RESULT = "cz.codex.rtl8153diagnostic.RECOVERY_USB_RESULT";
    static final String AUTO_LAUNCH = "usb_auto_launch";

    static boolean useAutoLaunch(Context context) {
        boolean tv = context.getPackageManager().hasSystemFeature(PackageManager.FEATURE_LEANBACK);
        return context.getSharedPreferences("ethernet", Context.MODE_PRIVATE)
                .getBoolean(AUTO_LAUNCH, !tv);
    }

    // Android resolves USB handlers before it runs app code. Disabling only
    // the attach activity keeps the normal launcher usable after Disconnect.
    private static void syncUsbHandler(Context context) {
        ComponentName handler = new ComponentName(context, UsbAttachActivity.class);
        PackageManager manager = context.getPackageManager();
        int desired = isEnabled(context) && useAutoLaunch(context)
                ? PackageManager.COMPONENT_ENABLED_STATE_ENABLED
                : PackageManager.COMPONENT_ENABLED_STATE_DEFAULT;
        if (manager.getComponentEnabledSetting(handler) != desired) {
            manager.setComponentEnabledSetting(handler, desired, PackageManager.DONT_KILL_APP);
        }
    }

    static boolean isEnabled(Context c){return c.getSharedPreferences("ethernet",Context.MODE_PRIVATE).getBoolean("connection_enabled",false);}
    static void setEnabled(Context c,boolean enabled){
        if(!c.getSharedPreferences("ethernet",Context.MODE_PRIVATE).edit().putBoolean("connection_enabled",enabled).commit())
            Log.e("EthernetRecovery","Could not persist connection state");
        syncUsbHandler(c);
    }
    static void resume(Context c){
        if(!isEnabled(c))return;
        try{c.startForegroundService(new Intent(c,EthernetVpnService.class).setAction("RESUME"));}
        catch(RuntimeException e){Log.w("EthernetRecovery","Automatic resume deferred; open app",e);}
    }
    @Override public void onReceive(Context c,Intent i){
        String a=i.getAction();
        if (Intent.ACTION_BOOT_COMPLETED.equals(a) || Intent.ACTION_MY_PACKAGE_REPLACED.equals(a)) {
            syncUsbHandler(c);
            resume(c);
        } else if (USB_RESULT.equals(a)) {
            // This callback is only a wake-up. UsbManager is authoritative.
            resume(c);
        }
    }
}
