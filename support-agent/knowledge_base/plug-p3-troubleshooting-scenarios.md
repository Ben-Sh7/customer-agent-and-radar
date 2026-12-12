# Nimbus Plug P3 troubleshooting scenarios

## How to use this Nimbus Plug P3 article

Find the section that matches what you see on your Nimbus Plug P3. Before anything else, check the LED. Solid white means online, blinking blue means pairing mode and blinking red means overload protection has tripped. If you notice heat damage, a burning smell or scorch marks, skip the troubleshooting, switch off the power at the fuse box if needed, stop using the plug and contact support.

## The plug has no light and does nothing

If a Nimbus Plug P3 shows no LED at all, test the wall outlet with a lamp or charger that you know works. Some outlets are controlled by a wall switch or protected by a breaker that has tripped.

Remove any appliance from the plug, take the plug out of the wall, wait a minute and insert it firmly into a different outlet. Press the button once. If the plug stays dark on a working outlet, contact support with the serial number. Do not open the plug to look inside.

## The LED is blinking red

A blinking red LED on the Nimbus Plug P3 means overload protection has tripped, and the app shows P07. The plug has cut power to protect itself.

Unplug the appliance that caused the overload, wait one minute, then press the plug button once to switch it on again. Check the appliance label. The limit is 10 A or 2300 W. Heaters, air conditioners, kettles and similar appliances often exceed or come close to it.

If the plug trips again with the same appliance, stop using that combination. If it blinks red with a very small load or with nothing connected, contact support.

## P07 appears only when the appliance starts

Appliances with motors or compressors, such as fridges, pumps, vacuum cleaners and some fans, can draw several times their running current for a moment when they start. The Nimbus Plug P3 may trip on that surge even though the label shows a wattage below 2300 W.

Recover the plug as for any P07 and connect that appliance directly to a wall outlet instead. A surge at start is a property of the appliance, and there is no setting in the app that raises the limit.

## P07 appears with a power strip

A power strip adds up everything connected to it. Several modest appliances together can go over 10 A. Unplug the strip, wait one minute and press the button once. Connect only one appliance to the Nimbus Plug P3 and avoid feeding a loaded strip through it.

## The LED keeps blinking blue

Blinking blue means the Nimbus Plug P3 is waiting to be paired. Open the app, go to Devices, tap Add device and scan the QR code on the plug label.

If a plug that was working is suddenly blinking blue, the button may have been held for 5 seconds by accident, for instance by furniture pressing against it. Move whatever touches it and add the plug again.

## I cannot get the plug into pairing mode

Hold the button on the Nimbus Plug P3 for a full 5 seconds without letting go, and release once the LED blinks blue. A short press only toggles the power, so letting go early looks like the plug simply switched on or off.

Make sure the plug is in a live outlet. If the LED is blinking red, clear the overload first: unplug the appliance, wait one minute, press the button once, then try pairing again. If the LED never blinks blue after several attempts, contact support.

## Setup fails or times out

When the app cannot complete setup of a Nimbus Plug P3, check the network first. The plug needs 2.4 GHz. It will not join a 5 GHz network. On a router with two network names, pick the 2.4 GHz one and type the password carefully.

Move closer to the router for setup. Turn off any VPN on the phone and check that the app has permission to use the camera and, if asked, to find devices on the local network. Guest networks and networks with a browser sign-in page do not work. Then hold the button for 5 seconds again and repeat the steps.

## I cannot scan the label because the plug is in the wall

Take the Nimbus Plug P3 out of the outlet, scan the QR code, and then plug it back in. If the label cannot be read because it is damaged, contact support. Scanning the label of a different plug adds the wrong one, so set up one plug at a time.

## The plug shows offline in the app

An offline Nimbus Plug P3 cannot be controlled from your phone, although its button and already synced schedules still work.

Check whether your other devices are online. If your whole network is down, fix the router or internet connection first. If only the plug is offline, unplug it for 10 seconds and plug it back in, then wait a few minutes.

If it stays offline, move it temporarily to an outlet near the router. If it connects there, the original outlet has too weak a 2.4 GHz signal. If you recently changed the Wi-Fi name or password or replaced the router, pair the plug again with the new details.

## The plug drops offline again and again

Frequent disconnects usually come from a weak signal or interference. Outlets behind a sofa, inside a metal cabinet or next to a microwave oven, cordless phone or baby monitor are difficult places for a 2.4 GHz device.

Move the Nimbus Plug P3 to another outlet or bring the router to a more central, open place. With a Nimbus Router R1, open Settings, then Wi-Fi, then Channel, and set a fixed 2.4 GHz channel of 1, 6 or 11. Error E205 in the app points to strong interference, so changing the channel is the right first step.

## The app shows E404

E404 means the Nimbus cloud cannot be reached. Wait a few minutes and try again. If it continues, check your firewall and DNS settings, including any content filter or parental control on the home network. Meanwhile, the button on the Nimbus Plug P3 still switches the power, and synced schedules keep running.

## The app says on but the appliance does nothing

First, check that the appliance has its own switch set to on. The Nimbus Plug P3 only supplies power and cannot press the start button of an appliance.

Appliances with touch or electronic controls often start in standby each time power returns. Test with a simple lamp that has a mechanical switch. If the lamp works, the plug is fine and the appliance is not suited to remote switching. If the lamp also stays dark, pull down to refresh the app, press the plug button twice, and check for a blinking red LED. If there is no output with a known good lamp, contact support.

## The app switch reacts slowly or shows the wrong state

A delay of a few seconds can happen when you are away from home or on a weak mobile connection. Close and reopen the app to refresh the state.

If the Nimbus Plug P3 is offline, the app may show the last state it knew, which might be out of date after someone pressed the button by hand. Restore the connection first. If commands are slow even at home next to the router, restart the plug by unplugging it for 10 seconds.

## My schedule did not run

Work through the likely causes in order.

Check that the schedule is switched on in the list and that the right days are selected. A schedule set for weekdays does nothing on Saturday. Check for a mix up between morning and evening if your phone uses a 12 hour clock.

Check that the Nimbus Plug P3 has synced the time with the internet at least once. A plug that was saved a schedule but never came online properly has no correct time. After the first sync, schedules keep running even without internet.

Then think about power. If the outlet was off at the scheduled time, for example because of a wall switch or a power cut, the action is missed and is not repeated later. If both power and internet were lost, the plug may not know the time until it reconnects.

Finally, check whether the plug was in overload. A plug blinking red will not switch on by schedule until you recover it.

## A schedule switches at the wrong time

Schedule times on the Nimbus Plug P3 follow the home time zone of the plug. Make sure the phone had the correct date, time and time zone when the schedule was created. Delete the schedule and create it again after correcting the phone settings. If you travel, remember that the plug keeps switching by home time.

After a clock change in spring or autumn, make sure the plug is online so that it can sync the time.

## The plug switches on or off by itself

Before suspecting a fault, look for a cause. Check the schedule list for an old or forgotten entry and check whether a timer is running. Ask others in the home whether they use the app or the button. Furniture or a pet touching the button can also toggle the Nimbus Plug P3.

A short off and on around 3 AM is consistent with an automatic firmware update restart. An off state with a blinking red LED is overload protection. If none of these explain it, delete all schedules and timers, watch the plug for a day with only a lamp connected, and contact support if it still switches unprompted.

## My timer did not finish

A timer on the Nimbus Plug P3 is cancelled if the plug loses mains power. Starting a new timer also replaces the previous one, and another person using the app may have done so. A schedule that runs during the countdown can change the state before the timer ends. Open the plug in the app, look at the Timer screen and start a new timer if none is shown.

## The plug did not come back correctly after a power cut

After mains power returns, the Nimbus Plug P3 restores the on or off state it had before and then reconnects to Wi-Fi. A router takes longer to start than the plug, so the plug may show offline for a few minutes.

If it is still offline after ten minutes while other devices are back, unplug it for 10 seconds. Check scheduled times that fell during the outage, since missed actions are not replayed.

## The plug clicks

A single click when the Nimbus Plug P3 switches on or off is normal, since it is the sound of the internal switch. Rapid repeated clicking, buzzing or crackling is not normal. Unplug the appliance and the plug, do not use it again and contact support.

## The plug or the appliance plug is hot

Slight warmth on a Nimbus Plug P3 during use is normal. It should never be too hot to touch. Heat often comes from a high load near the limit, a loose wall outlet or a plug covered by fabric or furniture.

If the plug is very hot, discoloured, melted or smells of burning, cut the power safely, do not reuse it and contact support. Have an electrician check an outlet that shows damage. Do not open the plug, since opened devices are not covered by the warranty.

## The plug got wet

Do not touch a wet Nimbus Plug P3 while it is in a live outlet. Switch off the power at the fuse box, then remove it. Do not try to dry it and use it again. The plug is for indoor, dry use, and water damage is not covered by the warranty.

## The firmware update failed with E301

Keep the Nimbus Plug P3 powered, wait five minutes and tap Update now again, found by choosing the plug, then Settings, then Firmware. If the update fails twice, contact support. There is no need to reset the plug, and resetting is not a fix for a failed update.

## When to contact support about the plug

Contact support if the Nimbus Plug P3 stays dark on a working outlet, blinks red with nothing connected, never enters pairing mode, fails an update twice, or shows any sign of heat damage.

Send the serial number starting with NP3, the email address on the owning account, what the LED does, any error code and the appliance that was connected, including its wattage. A replacement is possible for manufacturing defects within 24 months of purchase. Physical damage, water damage and opened or modified plugs are not covered.
