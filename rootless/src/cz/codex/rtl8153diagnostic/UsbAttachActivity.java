package cz.codex.rtl8153diagnostic;

import android.app.Activity;
import android.hardware.usb.UsbDevice;
import android.hardware.usb.UsbManager;
import android.os.Bundle;

/** Optional entry point for firmware that remembers a default USB handler. */
public final class UsbAttachActivity extends Activity {
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        // Never trust a device supplied to an exported activity. The service
        // enumerates the adapter again and verifies both USB and VPN access.
        if (UsbManager.ACTION_USB_DEVICE_ATTACHED.equals(getIntent().getAction())
                && RecoveryReceiver.isEnabled(this)) {
            UsbManager usb = getSystemService(UsbManager.class);
            for (UsbDevice device : usb.getDeviceList().values()) {
                if (DescriptorUtil.isTarget(device.getVendorId(), device.getProductId())
                        && usb.hasPermission(device)) {
                    RecoveryReceiver.resume(this);
                    break;
                }
            }
        }
        finish();
    }
}
