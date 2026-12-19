# Setup and recovery

## Initial setup

Install the signed APK and connect an adapter with USB ID `0bda:8153`. Open the app, select **Connect Ethernet** and approve Android's USB and VPN requests.

Use the directional pad to move between controls. A yellow outline indicates the current focus. Open **IP settings**. Choose DHCP, or use an unused address on your own network, preferably reserved in the router. The app accepts a CIDR prefix or a contiguous subnet mask, and comma-separated DNS servers. Never copy an example address without checking your network configuration.

**Fast native transfer (asynchronous USB)** is the recommended data path. After connecting, use **Check internet** to verify DNS and an HTTPS response.

### Connection priority and TUN address

Open **IP settings** while the app is disconnected. **USB Ethernet primary** starts the bridge when you select **Connect Ethernet**. **Wi-Fi primary, USB Ethernet backup** keeps the app on standby while Android reports a validated Wi-Fi connection. Select **Connect Ethernet** to arm it. After Wi-Fi fails the app starts the bridge, and after Wi-Fi is stable again it closes the bridge. Android’s connectivity validation may take time to detect an internet outage while Wi-Fi remains associated.

Select **USB Ethernet primary**, then enable **Built-in Ethernet backup**, **Wi-Fi backup**, or both. The diagram shows the chosen priority and backup. If the USB internet checks fail repeatedly and a selected Android network is validated, the app closes the USB tunnel. Android then chooses its system default network. If both Ethernet and Wi-Fi are connected, the firmware can still prefer Ethernet. The app checks internet reachability over TCP port 443 to `1.1.1.1` or `8.8.8.8` and verifies a reply through the USB adapter before restarting the tunnel. A failed recovery probe leaves traffic on the system network while the app retries.

Leave **Block connections without VPN** off when using automatic backup in either direction. Android VPN lockdown requires the USB tunnel to stay active. When no system network is available, how apps report or use VPN connectivity can vary by device.

**Automatic TUN address** chooses a private IPv4 address for the local VPN interface. To set it manually, turn that option off and enter an RFC 1918 IPv4 address outside the local subnets and DNS addresses. The USB adapter's **DHCP** or manual LAN configuration is set independently. Automatic backup in either direction and a manual TUN address require **Fast native transfer** with an updated native library.

The app uses a local VPN interface. It does not connect to a remote VPN server and does not encrypt local Ethernet traffic by itself. It occupies the device's VPN slot while connected.

## Saved connection state

- **Connect Ethernet** saves the user's requested enabled state.
- **Disconnect** clears it. It remains disabled after reboot until the user enables it again.
- Boot and package-update receivers honor that saved choice.
- An ongoing foreground service uses `START_STICKY` and a reconnect supervisor.
- Missing hardware releases the old TUN/USB connection and waits for the adapter.
- Reconnect attempts use a bounded delay. Old ARP caches and packet queues are cleared before a new session.
- Manual IP settings are retained; DHCP obtains a new lease when reconnecting.

## USB recovery on Android TV (0.6.4, build 28)

Leave **Let Android launch the app on USB attach** off for normal TV use. After the first connection, return to the home screen with Home. **Disconnect** turns recovery off. If **Wi-Fi primary** is selected, the bridge waits until Wi-Fi fails before requesting USB access.

On boot or wake the service checks for the adapter and existing permissions. If Android still grants access, the service reconnects in the background. If USB permission has expired, the service requests access when the screen is awake. Approve the system prompt once to continue. After a denial, use **Connect Ethernet** to retry manually. A new USB attachment or reboot can require another approval.

If the firmware remembers a default USB app or stops the service during standby, try the optional **Let Android launch the app on USB attach** setting under **IP settings**. Disconnect first, change the setting, save and reconnect. This mode uses Android's USB handler and may show the system's “Open app?” dialog. Confirming it resumes the service in the background. With either mode, Android can require renewed VPN consent in the app.

## Persistent USB permission

**Root:** the app and standard approval dialogs do not require root. The system-side persistent permission provisioning below requires an ADB shell with sufficient system privileges; it is not guaranteed to be available on an unrooted TV. Always-on VPN may be configurable without root through system settings.

Android can discard a temporary USB permission when hardware is disconnected or power is lost. The app cannot grant itself a privileged persistent permission. A default-handler selection may restore access automatically, depending on the TV firmware.

On the tested Philips TV, persistent access was provisioned once through ADB using the system `IUsbManager.setDevicePersistentPermission` API for the app's UID, user 0 and the particular USB device. The current attachment was also granted access with `grantDevicePermission`. This was a narrow system-side permission for that app/device pair; the app itself was not granted `MANAGE_USB`.

A different adapter or a fresh installation with a different UID can require separate provisioning. Do not assume that copying the APK copies these system permissions. The repository intentionally does not ship a hard-coded app UID or a tool that silently grants permissions on arbitrary devices.

In build 26 and earlier, the service waits for you to open the app and approve the adapter if access is missing.

## Android Always-on VPN

On the tested TV, a synthetic `am crash` test did not recover with `START_STICKY` alone. Enabling Android's **Always-on VPN** for this app provided automatic recovery in that test.

Use the system VPN settings, when available. Keep **Block connections without VPN** disabled so other network connections remain available while USB is absent.

On OLED909 firmware 228.214, the standard ADB shell could select the app without root. Check the existing selection first. If another VPN is configured, changing these settings replaces it.

```sh
adb shell settings get secure always_on_vpn_app
adb shell settings get secure always_on_vpn_lockdown
```

If the app setting is empty or `null` and you want RTL8153 as your always-on VPN, run the following and restart the TV.

```sh
adb shell settings put secure always_on_vpn_app cz.codex.rtl8153diagnostic
adb shell settings put secure always_on_vpn_lockdown 0
```

After reboot, repeat the two checks. Expect `cz.codex.rtl8153diagnostic` and `0`. We verified the service started and resumed after one USB approval on build 28. Other firmware may restrict these settings.

The app still honors its own **Disconnect** action. If you want to stop using this app as the system always-on VPN, remove it in the system VPN settings or clear that system configuration separately. Do not enable VPN lockdown for an adapter that may be unplugged unless you specifically intend to block fallback connectivity.

## Standby and limits

A short sleep/wake cycle and physical USB removal/reinsertion were tested. The app does not hold a permanent wake lock to prevent the TV from sleeping. Long deep-standby behavior and every vendor-specific process-killing policy have not been exhaustively tested.

Android **Force stop** is an intentional user action and is not bypassed. Open the app again after using it. Removing VPN consent or denying USB access also requires appropriate user action.

## Languages

The app follows Android's locale configuration: Czech, English, German, Spanish and French. Unsupported language lists fall back to English when no supported language matches. Regional variants use the corresponding language resources.

There is no in-app language selector. Newly generated messages use the current language. Historical log entries retain the language in which they were created. USB identifiers, JSON field names, protocol names and raw OS errors remain technical identifiers.
