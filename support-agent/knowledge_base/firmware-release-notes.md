# Firmware release notes for Nimbus Home devices

## How to read these release notes

These notes list firmware versions for the Nimbus Router R1, the Nimbus Cam C2 and the Nimbus Plug P3, newest first within each product. Version numbers belong to one product only: router version 1.4 and camera version 1.4 are unrelated.

Devices check for updates automatically and install them at 3 AM local time. To install sooner, choose the device in the Nimbus Home app, then Settings, then Firmware, and tap Update now. The device restarts once and the LED may blink for a few minutes. Do not unplug it during the update.

An update installs the newest release, which includes the fixes from earlier ones, so you do not need to install versions one at a time.

## Before and after installing a firmware update

Before a manual update, check that the device is powered from a reliable outlet with its own adapter and is online. For the Nimbus Router R1, pick a time when a few minutes without internet will not disrupt anyone. Cameras and plugs connected through the router lose their connection while it restarts.

After the update, wait for a solid white LED and check the Devices tab. If the app shows E301, keep the device powered, wait five minutes and retry. If it fails twice, contact support. Do not factory reset a device because an update failed.

Firmware cannot be rolled back from the app. If a problem appears after an update, restart the device first and then report it to support with the serial number and the version shown in the app.

## Nimbus Router R1 firmware 1.6.2 (November 2026)

This is a maintenance release for the Nimbus Router R1.

Fixed a problem where a small number of routers kept blinking amber for several minutes after the modem had already recovered from an outage. The router now asks the modem for an IP address again more promptly.

Improved stability when many devices reconnect at the same moment, for example after a power cut.

Fixed an issue where the channel shown in the app could differ from the channel in use after a restart.

## Nimbus Router R1 firmware 1.6.0 (September 2026)

Improved Auto channel selection. The Nimbus Router R1 is now better at avoiding crowded channels on 2.4 GHz when Channel is set to Auto. A fixed channel that you choose yourself is left unchanged.

Reduced brief disconnections that some users saw with 2.4 GHz devices placed far from the router.

Made the E205 interference warning less likely to appear after short bursts of interference, such as a microwave oven running for a minute.

## Nimbus Router R1 firmware 1.5.1 (June 2026)

Fixed a fault that could make the router report E404 for longer than necessary after the Nimbus cloud became reachable again.

Fixed a problem where changing the Wi-Fi password occasionally required a second restart before new devices could join.

This release contains security improvements. Installing it is recommended.

## Nimbus Router R1 firmware 1.4.0 (February 2026)

Added clearer reporting of WAN problems, so the app more reliably distinguishes E101, a missing link on the WAN port, from E102, no IP address from the modem. If you previously saw a general offline message, you may now see one of these codes.

Improved startup time after a safe restart, when the router is unplugged for 10 seconds and plugged back in.

## Nimbus Router R1 firmware 1.2.3 (September 2025)

Improved compatibility with a wider range of modems during first setup.

Fixed an issue where the LED could stay blinking blue after setup had finished, although the router was working. After updating, a working and online router shows solid white.

## Nimbus Router R1 firmware 1.1.0 (June 2025)

Fixed an issue where the Nimbus Router R1 occasionally needed a second restart after first setup before 2.4 GHz devices could find the network. This affected some homes where a camera or plug was added immediately after the router.

Improved the reliability of the safe restart: after unplugging the router for 10 seconds, the saved Wi-Fi name, password and channel are restored more consistently.

The 10-second factory reset with the reset button works as before and still erases all settings.

## Nimbus Cam C2 firmware 2.3.1 (November 2026)

Fixed a problem where the Nimbus Cam C2 could stay offline after the router restarted, until the camera was unplugged. The camera now keeps trying to rejoin the 2.4 GHz network.

Improved two-way audio with less echo when the phone speaker is loud.

Fixed an issue where some motion events appeared twice on the Activity tab.

## Nimbus Cam C2 firmware 2.2.0 (August 2026)

Improved the change between day picture and infrared night vision. The camera should no longer flicker back and forth in rooms with dim, changing light, such as a room lit only by a television.

Improved handling of large microSD cards formatted as exFAT, up to the supported 256 GB.

If a card was reported as unreadable with C12 before this update and still is afterwards, format it in the app under Camera settings, then Storage, after saving anything you need.

## Nimbus Cam C2 firmware 2.1.4 (May 2026)

Improved cloud uploads for customers with the paid cloud plan. The camera retries more sensibly on slow or unstable connections, which reduces C20 upload failures. When an upload does fail, the clip still stays on the microSD card.

Reduced false motion events caused by sudden changes of light, such as a lamp being switched on. Real movement in front of the camera is detected as before.

This release also contains security improvements.

## Nimbus Cam C2 firmware 2.0.0 (January 2026)

This is a larger release for the Nimbus Cam C2. It reworks how the camera connects to the Wi-Fi network and how it reports its status to the app.

Setup is more tolerant of slow connections. The blinking blue pairing light and the 15-second reset with the back button work as before.

Picture quality in 1080p was tuned for more natural colors in artificial light.

Existing settings and recordings on the microSD card are kept during this update. The update may take longer than usual, so leave the camera powered until the LED is solid white.

## Nimbus Cam C2 firmware 1.5.2 (August 2025)

Fixed an issue where the microphone could remain silent after many short two-way audio sessions until the camera restarted.

Fixed wrong times on some recordings after a power cut. The camera now sets its clock again when it reconnects.

## Nimbus Cam C2 firmware 1.3.0 (April 2025)

Improved the first connection to 2.4 GHz Wi-Fi during setup, particularly in homes with many neighbouring networks. If setup stopped partway on an older version, the camera can be updated once it is online.

Improved motion detection in low light, when the camera is using infrared night vision.

Fixed a rare problem where a microSD card formatted as FAT32 was not recognised after the camera restarted.

## Nimbus Plug P3 firmware 1.4.0 (October 2026)

Improved timers and schedules on the Nimbus Plug P3. A timer and a schedule set on the same plug now behave more predictably: the most recent action determines whether the plug is on or off until the next scheduled time.

Fixed a problem where the app could show the old on or off state for a while after someone pressed the button on the plug.

## Nimbus Plug P3 firmware 1.3.2 (July 2026)

Fixed an issue where a schedule could run at the wrong hour after a daylight saving time change. If your schedules were off by an hour, check them once after installing this version.

Improved reconnection to 2.4 GHz Wi-Fi after the router restarts.

## Nimbus Plug P3 firmware 1.3.0 (April 2026)

Saved schedules are now kept more reliably through a short power cut. As before, the plug needs to have synced the time with the internet at least once for schedules to run.

Improved the reporting of overload events, so P07 appears in the app once the plug is able to report it. The protection itself and the limit of 10 A or 2300 W are unchanged: the plug switches off and the LED blinks red.

## Nimbus Plug P3 firmware 1.1.5 (November 2025)

Made pairing more reliable when the 5-second button hold is used. The LED blinks blue when the plug is ready.

Fixed a rare case in which the plug stopped answering app commands although its LED stayed solid white. Unplugging the plug was the workaround before this update.

## Nimbus Plug P3 firmware 1.0.3 (June 2025)

Fixed an issue where a short press on the plug button could be registered twice, switching the Nimbus Plug P3 on and straight off again.

Fixed a problem where a newly created schedule did not run until the plug had been unplugged once.

Improved time syncing after setup, so schedules become usable sooner. The plug still needs to reach the internet at least once before schedules can run.

## Why is my device not on the newest version?

A device that was powered off or offline at 3 AM local time misses that update window. Connect it, confirm that the LED is solid white and use Update now, or leave it powered and online so it can update automatically.

A device you have just bought may ship with an older version. It can update after setup. If Update now is not offered but the version seems older than the one listed here, restart the device and check again later. If it still does not update, contact support with the serial number.

## Problems that started after a firmware update

It is normal for a device to be offline briefly while it restarts. If it has not returned after several minutes, unplug it for 10 seconds and plug it in again. All router settings are kept by this kind of restart.

If a camera or plug still does not come back, check that the router is online, then that the Wi-Fi name and password are unchanged. Only after that consider resetting and setting up the camera or plug again. When you report the problem, tell support what changed, when it started and which version the app shows.
