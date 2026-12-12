# Nimbus Plug P3 user manual

## About the Nimbus Plug P3

The Nimbus Plug P3 is an indoor smart plug. It sits between a wall outlet and an appliance so that you can switch the appliance on and off from your phone, run it on a schedule or set a timer. It has one button on the body for switching power by hand and for pairing.

The Nimbus Plug P3 is managed with the Nimbus Home app for phones. There is no web interface. It connects only to 2.4 GHz Wi-Fi and is rated for a maximum of 10 A, or 2300 W.

This manual covers safety, setup, everyday control, schedules, timers, overload protection, updates and replacement. For help with a specific symptom, see the Nimbus Plug P3 troubleshooting scenarios article.

## Safety first

### Load limit

The Nimbus Plug P3 supports up to 10 A or 2300 W, and neither figure may be exceeded. In a region with a lower mains voltage, the 10 A limit is reached at a lower wattage than 2300 W, so check the current rating on your appliance as well as its power.

Do not connect heaters, air conditioners or other high-power appliances that exceed the limit. Some appliances draw much more for a moment when their motor starts than they do while running. Fridges, pumps, compressors and power tools are examples. An appliance that seems to be within the limit on paper can still trip the protection when it starts.

### What to plug in and what not to

Lamps, fans within the rating, chargers, decorations and similar small appliances are typical uses for the Nimbus Plug P3.

Think carefully before putting anything on a schedule or remote control if it could cause harm when it switches on while nobody is watching. Irons, hair straighteners, cooking appliances and portable heaters should not be controlled this way, whatever their wattage. Do not use the plug for medical equipment or anything that must never lose power. A switched off plug or an overload trip would cut it without warning.

### Where to install it

Use the Nimbus Plug P3 indoors only. Keep it dry and away from sinks, baths and places where water can splash. Plug it directly into a wall outlet that you can reach easily. Do not plug one smart plug into another, do not connect a power strip loaded with several appliances, and do not cover the plug with furniture, curtains or bedding.

Stop using the plug if it is cracked, smells of burning, shows scorch marks or has loose pins. Do not open it. Opened or modified devices are not covered by the warranty.

## What you need before setup

### Account and app

Install the Nimbus Home app, tap Sign up and confirm your email address. You need an account before you can add a plug. If your home uses a Nimbus Router R1, set up the router first, because the plug connects through your home network.

### Wi-Fi

The Nimbus Plug P3 joins only 2.4 GHz networks. It cannot use 5 GHz. The Nimbus Router R1 broadcasts both bands under one name and the app picks the right band during setup. On a router that shows two names, choose the 2.4 GHz name. Have the password ready and remember that it is case sensitive.

Avoid guest networks and networks that need a sign-in page in a browser. The plug has no screen and cannot sign in that way.

### Serial number

The label on the Nimbus Plug P3 carries the QR code and the serial number, which looks like NP3-1001. Note it down or photograph the label before you plug it in behind furniture. After setup the serial number is also shown in the app under Device info.

## The button and the LED

### The button

The single button on the Nimbus Plug P3 has two functions.

- A short press switches the power on or off.
- Holding the button for 5 seconds, until the LED blinks blue, starts pairing mode.

A short press works even when your internet is down, so you are never locked out of the appliance connected to the plug.

### The LED

- Solid white means the plug is working and online.
- Blinking blue means the plug is in setup or pairing mode.
- Blinking red means overload protection has tripped.

The LED describes the state of the plug itself. To know whether power is currently flowing to your appliance, look at the switch state in the app or at the appliance.

## Setting up the plug

### Add the plug in the app

1. Plug the P3 into a wall outlet, with nothing connected to it yet.
2. Press and hold the button for 5 seconds until the LED blinks blue.
3. Open the app, go to the Devices tab and tap Add device.
4. Scan the QR code on the plug label.
5. Choose your 2.4 GHz network and enter the password.
6. Wait for a solid white LED.

Because the label faces the wall once the plug is inserted, scan the code before inserting it, or photograph the label and scan the photo from a second screen.

### Finish setting up

1. Give the plug a name that says what it controls, such as Desk lamp.
2. Tap the switch in the app and listen or watch for the plug to respond.
3. Unplug nothing yet; first confirm the app shows the plug as online.
4. Connect your appliance and turn its own power switch to on.
5. Test on and off once from the app and once with the button.

### If setup does not finish

Check that the LED is still blinking blue. If it stopped, hold the button for 5 seconds again. Stand near the router during setup and confirm that the network you chose is 2.4 GHz. Temporarily turn off any VPN on your phone, close and reopen the app, and try again. If the password was wrong, the plug stays in pairing mode or returns to it, and you can simply repeat the steps with the correct one.

## Everyday control

### Switching from the app

Open the Devices tab and tap the switch next to the plug. The change normally happens within a second or two. You can switch the plug from anywhere, as long as the phone and the plug both have an internet connection.

If the app shows the plug as offline, commands from the phone cannot reach it. Saved schedules that have already synced still run, and the button on the plug still works.

### Appliances with their own switches

The Nimbus Plug P3 can only supply or cut power. It cannot press buttons on the appliance. An appliance that needs a button press after power returns, such as many devices with electronic controls, will stay in standby when the plug switches on.

To use an appliance with the plug, leave its own switch in the on position. A lamp with a mechanical switch is ideal. A lamp with a touch control usually is not, because it may start in the off state each time power returns.

### After a power cut

When mains power returns, the Nimbus Plug P3 goes back to the on or off state it had before the outage, then reconnects to Wi-Fi. Reconnecting can take a few minutes, especially if your router is still starting. If an appliance should not restart by itself after a power cut, do not leave it connected to the plug unattended.

## Schedules

### How schedules work

A schedule switches the Nimbus Plug P3 on or off at a set time, on the days you choose. Schedules are useful for lamps while you are away, a fan in the evening or chargers that should not stay on all night.

Schedules need the plug to have synced the time with the internet at least once. In practice this happens shortly after setup, as soon as the LED is solid white. After that, saved schedules keep running on the plug even if your internet goes down. Your phone does not need to be at home, switched on or connected for a schedule to run.

What you cannot do while the internet is down is create or edit schedules from the app, or switch the plug remotely. Changes made while the plug is offline do not reach it until it is back online, so check the schedule list after an outage if you tried to change something during it.

After a power cut that happens at the same time as an internet outage, the plug may not know the current time until it has reached the internet again. Scheduled actions can then be skipped. Once the connection returns, the plug syncs and schedules continue from the next set time.

### Create a schedule

1. Open the plug in the Devices tab.
2. Tap Schedules, then Add.
3. Choose On or Off.
4. Set the time and the days.
5. Save, and check that the schedule is switched on in the list.

A schedule performs one action. To run a lamp from evening until night, create one On schedule and one Off schedule.

### Editing and turning off schedules

Tap a schedule in the list to change its time or days. Use the switch beside it to pause it without deleting it, which is handy during holidays or a change of routine. Delete schedules you no longer need, so that an old one does not surprise you months later.

If two schedules are set for the same minute with opposite actions, the result is not predictable. Keep at least one minute between them.

Schedule times follow the home time zone of the plug. Travelling with your phone to another time zone does not move the times at which the plug at home switches.

### Manual control during a schedule

You can switch the plug by hand or from the app at any time. A manual change holds until the next scheduled action, which then applies as usual. If you turn a lamp off early and a later Off schedule runs, nothing visible happens.

## Timers

A timer is a one time countdown. Use it when you want something to switch off after a while without creating a permanent schedule, for example a fan for thirty minutes or a charger for two hours.

Open the plug in the app, tap Timer, choose how long, choose whether the plug should end up on or off, and start. The app shows the time remaining. You can cancel a running timer from the same screen.

A timer runs once. Starting a new timer replaces the one already running. A schedule that falls during a timer still runs, and the timer still performs its own action when it ends. If the plug loses mains power, a running timer is cancelled, so start it again after the power returns.

## Using several plugs

You can add more than one Nimbus Plug P3 to the same account. Name each by its place and purpose, such as Bedroom fan or Hall lamp, so that you never switch the wrong one. Each plug has its own schedules, timers, serial number and warranty.

Set up one plug at a time. When several plugs are blinking blue together, it is easy to scan one label and configure another by mistake.

## Network changes and moving the plug

The Nimbus Plug P3 remembers the Wi-Fi name and password used during setup. If you change them, replace the router or factory reset a Nimbus Router R1, pair the plug again by holding the button for 5 seconds until the LED blinks blue and adding it in the app with the new details. Check your schedules afterwards.

Moving the plug to another outlet in the same home needs no new setup. Unplug it, plug it in at the new place and wait for the solid white LED. Make sure the new spot has a usable 2.4 GHz signal.

Before giving a plug away, remove it from your account in the Devices tab and delete its schedules. The new owner pairs it with their own account.

## Overload protection

If the connected load is too high, the Nimbus Plug P3 switches off to protect itself, the LED blinks red and the app shows error P07. This is a safety function, not a fault by itself.

To recover, unplug the appliance that caused the overload, wait one minute, then press the plug button once to switch it on again. Check the appliance rating before connecting it again. Do not keep retrying with the same appliance. If the plug trips again, that appliance is not suitable for the P3.

If the LED blinks red with nothing connected, stop using the plug and contact support.

## Firmware updates

The Nimbus Plug P3 installs firmware updates automatically at 3 AM local time. It restarts once during the update and the LED may blink for a few minutes. The connected appliance may lose power briefly during the restart, so take this into account for anything that runs overnight.

To update by hand, open the app, choose the plug, then Settings, then Firmware, and tap Update now. Do not unplug the plug while the update runs. If the app shows error E301, keep the plug powered, wait five minutes and retry. If it fails twice, contact support. Do not reset the plug because of a failed update.

## Care, warranty and support

Unplug the Nimbus Plug P3 from the wall before cleaning and wipe it with a dry cloth. Never use water or sprays.

The plug has a warranty of 24 months from the date of purchase for manufacturing defects. Water damage, physical damage, damage from improper power and opened or modified devices are not covered. A replacement request needs the serial number starting with NP3 and the email address on the account that owns the plug. After approval, an RMA number is issued. Each device can be replaced once.

The Nimbus Plug P3 does not measure or report how much energy an appliance uses. If you need consumption figures, the app cannot provide them for this model.
