# RTL8153 USB permission helper for Android TV 14

Use this optional tool if your TV repeatedly asks for USB access after a restart or wake. This helper needs no APK installation or root shell. It uses the USB management permission already held by the ADB shell on some TVs. If the TV denies that permission, stop.

## What this changes

The optional `grant` command lets the installed RTL8153 app access the matching USB adapter after Android redetects it, without asking you to approve each attachment. Use it only with an app and adapter you trust. Android stores the decision for an app UID and USB device filter. Identical adapters with matching descriptors and serial numbers can share a filter. A different adapter, changing descriptors or reinstallation with a new UID may require another grant.

The helper never opens the adapter, starts the app, changes a default handler, configures a VPN or loads a driver. It does not grant MANAGE_USB to the app. It has no resident service. Removing the helper leaves the decision in Android.

## Before you start

- Use the TV owner profile (Android user 0) on Android 14, with exactly one RTL8153 (0bda:8153) that supports CDC ECM connected.
- Install the [official rootless APK v0.6.4](https://github.com/johnfromul/rtl8153-root-rootless-implemetation-PhilipsOLED909/releases/tag/v0.6.4). The helper requires the published signing certificate and rejects shared UIDs.
- For automatic recovery, keep your working VPN authorization and Always-on VPN setup. Leave **Let Android launch the app on USB attach** off. Use **Home** after connecting. **Disconnect** turns off automatic recovery. Keep the native driver and rootless bridge from competing for the adapter.
- Extract the ZIP. Open a terminal in the folder containing `rtl8153-usb.jar`. Use a trusted computer with Android Platform Tools and an authorized ADB connection. Confirm `adb devices` shows the correct TV. If several devices are connected, replace `adb` with `adb -s YOUR_TV_SERIAL` on every line.
- The JAR runs as the ADB shell. Review the included source and compare the JAR SHA-256 with the value in the v0.6.4 release notes before running it.

## 1. Check compatibility

Use the following commands one at a time. Stop if any command fails.

```sh
adb push rtl8153-usb.jar /data/local/tmp/rtl8153-usb.jar
adb shell chmod 400 /data/local/tmp/rtl8153-usb.jar
adb shell "CLASSPATH=/data/local/tmp/rtl8153-usb.jar app_process /system/bin RtlUsb check"
```

Look for `signer OK`, `MANAGE_USB check passed` and `Read-only check complete`. The app UID is detected automatically. This checks compatibility only. Step 3 shows whether a persistent decision exists.

## 2. Allow persistent USB access

Run this only if you want Android to remember the grant. It may affect future sessions even after a reboot. Android 14's setter offers persistent allow or persistent deny. There is no reset to “ask each time” in this helper.

```sh
adb shell "CLASSPATH=/data/local/tmp/rtl8153-usb.jar app_process /system/bin RtlUsb grant"
```

Expect `Persistent request accepted by Android`. If a USB prompt was already visible, it can still require dismissal. Judge the result after the next reconnection.

## 3. Verify and clean up

```sh
adb shell "dumpsys usb | grep -A 16 device_persistent_permissions | grep -E 'device_persistent_permissions|vendor_id=|product_id=|uid=|is_granted='"
adb shell rm -f /data/local/tmp/rtl8153-usb.jar
```

In the same persistent entry, look for vendor_id 3034, product_id 33107, your app's UID from step 1 and `is_granted=true`. These IDs are in decimal. The filtered command is a quick check for the Philips USB dump format. If the output is ambiguous, inspect the permissions_manager section of `adb shell dumpsys usb` locally. Avoid sharing the full dump because it can contain serial numbers.

Check again after deep standby and a full reboot, before manually opening the app or accepting a new permission prompt. Only the first command in step 3 is needed. Note whether Ethernet reconnects and whether any dialog asks for USB access, opening the app or VPN approval. These are separate prompts. When done, turn off ADB debugging if you no longer need it.

## Optional persistent block

If you intend to block access for the current UID and matching device, repeat step 1 and use the command below **instead of** the grant. Then repeat step 3 looking for `is_granted=false`. A persistent denial may override normal USB consent. Run the grant command again to allow access.

```sh
adb shell "CLASSPATH=/data/local/tmp/rtl8153-usb.jar app_process /system/bin RtlUsb deny"
```

## Test results on Android 14 and firmware 228.214

**Philips 77OLED849/12, unrooted.** A community tester confirmed the persistent USB entry for the signed v0.6.4 app with Always-on VPN enabled. After a full reboot, Android showed no USB prompt and the VPN was active. **Deep standby is pending.** The report did not include a separate traffic test after reboot.

On a Philips OLED909 with firmware TPM231WW_R.201.100.228.214, the official v0.6.4 app and Android 14, an ordinary ADB shell (UID 2000, SELinux enforcing) successfully set the persistent entry. A separate ADB call confirmed it for the adapter and the app UID. The TV had Magisk installed. The native r8152 connection stayed up throughout. This test verified permission storage only.

## Build from source

The helper uses Android's internal [UsbService API](https://github.com/aosp-mirror/platform_frameworks_base/blob/android-14.0.0_r1/services/usb/java/com/android/server/usb/UsbService.java#L422-L435). Firmware support varies.

To rebuild on macOS or Linux, install JDK 17 with the jar --date option, Android SDK Platform 34 and Build Tools 36.0.0, set ANDROID_HOME and put the JDK on PATH. Run `sh build.sh`. The JAR contains only classes.dex. Run it on the TV as shown above.

JAR SHA-256

```text
2e788ef5f54ea53305f39a3e8c5a70e06f0b232cc3a43807348858cb350ae34b
```
