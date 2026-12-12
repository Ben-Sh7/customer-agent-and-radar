# Home network basics for Nimbus Home customers

## Why your home network matters

Nimbus devices depend on your home network. The Nimbus Router R1 connects to your internet provider through a modem, and the Nimbus Cam C2 and Nimbus Plug P3 connect to Wi-Fi. When something goes wrong, it helps to know which link in the chain has failed, because resetting a camera will not fix a modem that has no internet.

This article explains the pieces in plain language and how to narrow a problem down.

## Modem, router and Wi-Fi: what each one does

The modem is the box that connects your home to your internet provider's line. It is often supplied by the provider. The router shares that one connection among your devices and creates your local network. Wi-Fi is the wireless part of that local network.

Some providers supply a single box that acts as modem, router and Wi-Fi access point together. Others supply only a modem.

The internet and Wi-Fi are not the same thing. Your phone can show a full Wi-Fi signal while the internet is down, because the signal only shows the link between the phone and the router. A blinking amber LED on the Nimbus Router R1 tells you the router has no internet connection, even if your devices still show Wi-Fi bars.

## Connecting the Nimbus Router R1 to your modem

Run a network cable from the modem to the blue WAN port on the back of the Nimbus Router R1. The other ports are not for the modem. A cable in the wrong port is one of the most common reasons for a router that stays offline after installation.

Start the modem first and wait until it has finished booting, then power the router. The router is online when its LED is solid white. During setup it blinks blue, and you complete setup in the Nimbus Home app.

E101 means the router detects no link on the WAN port: check both ends of the cable and try another one. E102 means there is a link but the modem gave no IP address: restart the modem, wait 60 seconds and then restart the router.

## Using the R1 with a provider box that already has Wi-Fi

If your provider's box is also a router, adding the Nimbus Router R1 behind it creates two routers in a row, often called double NAT. Ordinary browsing usually works, but it can cause confusion.

The most common symptom is two Wi-Fi networks in the same home. Phones and devices may join either one, and two nearby transmitters can interfere with each other. Connect your Nimbus Cam C2, Nimbus Plug P3 and phone to the Nimbus network so that everything is in one place.

If your provider allows it, you can turn off Wi-Fi on their box, or switch it to bridge mode so that only the R1 does the routing. The exact steps depend on the provider's equipment, so ask them. Changing this may affect other services from your provider, such as telephone or television, so check before you change anything.

## Local network addresses and what an IP address is

An IP address is the number a device uses on a network. Your router gets one address from the modem and hands out local addresses to phones, cameras and plugs. You normally never need to look at these.

The error E102 is the one time an address matters to most people: it means the router asked the modem for an address and did not get one. A modem that has been running for a long time, or that was connected to different equipment before, may need a restart before it gives an address to a new router. Unplug it, wait, and let it start fully before powering the router.

## Understanding 2.4 GHz and 5 GHz

The Nimbus Router R1 is dual band and broadcasts 2.4 GHz and 5 GHz under one network name. Your phone or laptop picks a band by itself.

5 GHz is faster but covers a smaller area and passes through walls poorly. 2.4 GHz reaches farther but is slower and more crowded, since many household devices and neighbouring networks use it.

The Nimbus Cam C2 and Nimbus Plug P3 work only on 2.4 GHz. You do not need to create a separate network for them with the R1, because the app picks the right band during setup. A phone connected to 5 GHz can still control a camera or plug on 2.4 GHz under the same network.

If you use other network equipment with separate names for the two bands, connect the camera and plug to the 2.4 GHz name.

## Choosing where to put the router

Put the Nimbus Router R1 in a central, open place, at least one meter off the floor. A shelf in a hallway or living area is usually better than the corner where the provider's cable happens to enter.

Avoid closed cabinets, the space behind a television and the floor under a desk. Thick masonry, concrete floors, large mirrors, metal shelving and fish tanks all weaken the signal. Microwave ovens, cordless phones and baby monitors interfere with 2.4 GHz.

If the modem is in a bad spot, a longer network cable lets you move the router to a better one while the modem stays put.

## Testing coverage room by room

Before moving anything, find out where the problem really is. Run a speed test on your phone next to the router, then repeat it in the rooms where you have trouble, using the same phone and test each time. Write down the results.

If the speed is poor even next to the router, restart the modem and router and then test with a computer connected by cable if possible. A poor wired result points to the internet connection, so contact your provider. If the speed is good near the router and poor far away, work on placement and channel.

For a camera or plug, hold your phone where the device will sit. If your phone struggles to load anything there on your home Wi-Fi, the device will likely struggle too. Move the router or the device before mounting anything permanently.

## Wi-Fi interference and channels

Neighbouring networks share the same airwaves. In apartment buildings this is often the reason a connection is fine in the morning and poor in the evening.

To change the channel, open the Settings tab in the Nimbus Home app, then Wi-Fi, then Channel. Auto is a reasonable starting point. If you have drops, switch to a fixed channel. On 2.4 GHz use 1, 6 or 11, because they do not overlap with each other. Picking a channel in between usually makes matters worse.

Change one thing at a time and give it a day, so you know what helped. E205 means strong interference was detected. Besides changing the channel, move the router away from likely sources such as a microwave oven or a baby monitor.

## Choosing a Wi-Fi name and password

Choose a network name that does not reveal your family name or flat number. Use a long Wi-Fi password that is different from your Nimbus Home account password. The two are separate: one lets devices join your network, the other lets a person sign in to the app.

If setup of a camera or plug fails, retype the Wi-Fi password carefully, watching for capital letters and similar characters. When you change the Wi-Fi name or password, devices that only know the old details drop off and must be connected again, so plan the change for a time when you can deal with that.

## Firewalls, DNS and reaching the Nimbus cloud

The app and your devices need to reach the Nimbus cloud over the internet. E404 means the router is online but cannot reach it.

DNS is the system that turns service names into addresses. If DNS is broken or filtered, some services fail while others work. A firewall, content filter, ad blocker or security product on your network or your provider's box can also block the connection.

To narrow it down, wait a few minutes, because the cause may be temporary. Then pause any filtering tool you added, return custom DNS settings to your provider's default and restart the modem and router. If E404 disappears, turn your tools back on one at a time to find the one responsible.

## VPNs, guest networks and public Wi-Fi

A VPN on your phone can get in the way of adding a device, because setup expects your phone to be on the home network. Turn the VPN off while you add a camera or plug, and turn it back on afterwards.

Guest networks on other equipment often keep devices separated from each other. Set up Nimbus devices with your phone on your main home network, not a guest network.

Networks in hotels, dormitories and offices that show a sign-in page in a browser are generally unsuitable, because the Nimbus Cam C2 and Nimbus Plug P3 have no screen for completing such a page.

## Finding the broken link: a simple order of checks

Work from the outside in. This keeps you from resetting devices that were never at fault.

First, look at the modem's lights and ask whether your provider reports an outage. Second, look at the router: solid white is good, blinking amber means no internet, solid red means a hardware fault. Third, check whether your phone can browse on the home Wi-Fi. Fourth, look at the individual camera or plug.

If everything is offline, the problem is almost always the modem, the internet service, the router or power. If only one device is offline, look at that device, its outlet and its distance from the router.

## After a power cut or a modem replacement

After a power cut, equipment starts at different speeds. The router may be ready before the modem is, and may blink amber for a while. If it does not recover, unplug both, wait 60 seconds, start the modem, wait until it is ready and then start the router.

A new modem from your provider can also leave the router waiting for an address. Restart the modem and then the router. You do not need to factory reset the Nimbus Router R1 for this, and doing so would erase your Wi-Fi name and password and force you to set up connected devices again.

## Keeping your network safe

Keep firmware updates on their automatic schedule and do not keep devices unplugged at night for long periods, so they can update at 3 AM local time. Use separate, strong passwords for Wi-Fi and for your Nimbus Home account.

Give your Wi-Fi password only to people you trust, and change it if you think it has spread too far. Review household sharing in the app now and then. Place the Nimbus Router R1 where visitors cannot easily press its reset button or pull its cables.

## What to tell your provider or Nimbus support

Contact your internet provider when the modem shows a fault, when a computer connected straight to the modem has no internet, or when speeds are poor even over a cable.

Contact Nimbus support when the modem works but the Nimbus Router R1 does not after the steps above, when the router shows solid red, or when a Nimbus device stays offline on a network that works for everything else. Include the serial number, the LED color, any error code, what your modem is doing and what you have already tried. Never include your Wi-Fi or account password.
