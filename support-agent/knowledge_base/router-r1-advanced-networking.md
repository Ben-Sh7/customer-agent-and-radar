# Nimbus Router R1 advanced networking

## Who this Nimbus Router R1 networking article is for

This article explains the network features of the Nimbus Router R1 for people who want to run a printer at a fixed address, open a port for a game, use a work VPN, or connect the router behind a modem that already does routing. You do not need any of these settings for normal browsing and streaming.

All settings are in the Nimbus Home app, mostly under Settings, then Network. The Nimbus Router R1 has no web interface. Instructions written for other routers that tell you to type an address into a browser do not apply.

Before you change anything, write down the current value or take a screenshot. If the internet stops working after a change, you can then put the old value back. Changing network settings can interrupt connections for a short time, and you do not need to factory reset the router to undo a setting.

## DHCP on the Nimbus Router R1

### What DHCP does

DHCP is the service that hands out addresses. When a phone, laptop, camera or plug joins your network, the Nimbus Router R1 gives it an IP address, tells it that the router is the way to the internet, and tells it which DNS server to use. The address is lent for a limited time, called a lease, and is renewed automatically.

In normal router mode the Nimbus Router R1 runs DHCP for your home network. By default its own address is 192.168.50.1, and it hands out addresses from 192.168.50.100 to 192.168.50.249. Addresses below 100 are left free for devices that you configure by hand.

The router is also a DHCP client on its WAN side. It normally receives its own outside address from your modem or provider. When that fails, the app shows E102.

### Changing the address range

1. Tap Settings, then Network, then DHCP.

2. Change the start and end of the address range, or the lease time.

3. Tap Save.

4. Restart devices that keep an old address, or turn their Wi-Fi off and on.

The range must be large enough for every device in your home, including devices that visit only occasionally. A very small range can leave new devices unable to connect. The default lease time is 24 hours. A shorter lease can help in a home with many visitors.

### Address reservations

A reservation makes the Nimbus Router R1 always give the same IP address to a particular device. This is the best way to give a printer, a network storage box or a game console a stable address, because nothing has to be configured on the device itself.

1. Tap Settings, then Network, then DHCP, then Reservations.

2. Tap Add and choose the device from the list of connected devices.

3. Accept the suggested address or enter another one on your network.

4. Save, then disconnect and reconnect the device.

A reservation is tied to the hardware address of the device. Phones and laptops that use a private or random Wi-Fi address may not match their reservation. Turn that option off on the device for your home network.

## DNS on the Nimbus Router R1

### Automatic and custom DNS

DNS translates a website name into the numeric address needed to reach it. By default the Nimbus Router R1 uses the DNS servers supplied automatically by your internet provider. Devices on your network ask the router, and the router passes the question on.

You can enter your own DNS servers under Settings, then Network, then DNS. Choose Manual, enter a primary and a secondary address, and save. To go back, choose Automatic. Use addresses from a DNS service that you trust, because the DNS operator can see which site names your home looks up.

### Signs of a DNS problem

A DNS problem often looks like "connected but no websites load". The router light can be solid white, and an app that already knows an address may keep working while web pages fail with a message that the server name cannot be found.

If you set custom DNS servers, check for a typing mistake first, then switch back to Automatic and test again. Then turn Wi-Fi off and on at the affected device, so that it forgets old answers. If only one device is affected, look for a DNS setting on that device or a security app that replaces it.

The app error E404 means the router is online but cannot reach the Nimbus cloud. A DNS service that filters or blocks addresses can cause it. Wait a few minutes, then try Automatic DNS. Also check any firewall between the router and the internet.

## Internet connection types on the Nimbus Router R1

The Nimbus Router R1 supports three ways of connecting on the WAN side, found under Settings, then Network, then Internet connection.

Automatic is the default and is right for most cable and fiber connections. The router receives its address from the modem or provider.

PPPoE is used by some providers and needs the user name and password from your provider. If the router stays on blinking amber on such a line, re-enter both, paying attention to capital letters. Make sure the old router or the modem is not holding the same session open. Restarting the modem and waiting a few minutes often releases it.

Static is for connections where the provider gave you a fixed address, subnet mask, gateway and DNS servers. Enter them exactly as written. A single wrong digit prevents the connection. Do not choose Static just to keep your home devices at fixed addresses. Use DHCP reservations for that.

## Port forwarding on the Nimbus Router R1

### What port forwarding is for

By default the Nimbus Router R1 blocks connections that start on the internet and try to reach a device in your home. Port forwarding makes an exception: traffic arriving on a chosen port is sent to one device. It is used for some game servers, remote desktop tools and home servers.

The Nimbus Cam C2 and the Nimbus Plug P3 do not need any port forwarding. They connect outward to work with the Nimbus Home app. Never forward a port to them.

### Creating a port forwarding rule

1. Give the target device a DHCP reservation first, so that its address does not change.

2. Tap Settings, then Network, then Port forwarding.

3. Tap Add rule and choose the device.

4. Enter the external port, the internal port and the protocol: TCP, UDP or both.

5. Name the rule, then tap Save.

The program or game that needs the port tells you which numbers and protocol to use. You can also forward a range of ports.

### Port forwarding does not work

Work through these checks in order:

- The program on the target device must be running and listening on the port. A closed program looks the same as a closed port.
- The firewall on the target computer or console must allow the connection.
- The rule must point to the current address of the device. Compare it with the connected devices list.
- Test from outside your home, for example with a friend or on a mobile data connection. Many tests from inside your own Wi-Fi fail even when the rule is correct.

If all of these are fine, look at the WAN address shown under Settings, then Network, then Internet connection. If it begins with 10, with 192.168, or with 172.16 through 172.31, there is another router in front of the Nimbus Router R1. See the double NAT section. An address between 100.64 and 100.127 usually means your provider shares one public address among several customers. In that case no rule on your router can work, and you need to ask the provider for a public address.

### Automatic port opening and safety

The Nimbus Router R1 has a UPnP switch under Settings, then Network, then Port forwarding. UPnP lets programs open ports on their own. It is off by default. Turn it on only if a game console or program needs it and you trust the devices on your network.

Open only the ports you need, and delete rules you no longer use. Exposing a computer to the internet carries a risk, especially if it has weak passwords or missing updates.

## Double NAT with the Nimbus Router R1

### How double NAT happens

NAT is how a router lets many devices share one internet address. Double NAT means two routers in a row are each doing it. This is common when the box from your internet provider is a combined modem and router, and you plug the Nimbus Router R1 into it.

Browsing and streaming usually work fine. Problems appear with online games that report a strict or moderate NAT type, with port forwarding, with some voice and video calls, and with some VPN connections. You may also have two Wi-Fi networks that interfere with each other.

### How to confirm double NAT

Open Settings, then Network, then Internet connection, and look at the WAN address. If it is a private address, beginning with 10, with 192.168, or with 172.16 through 172.31, the device in front of the Nimbus Router R1 is also routing.

### How to fix double NAT

The preferred fix is to set the provider box to bridge mode, sometimes called modem mode, so that only the Nimbus Router R1 routes. The setting is on the provider box, not in the Nimbus Home app. Your provider can tell you how, or whether it is possible. After changing it, unplug both devices, wait 60 seconds, start the provider box first and then the router.

If the provider box cannot be bridged, you have two other choices. You can put the Nimbus Router R1 into bridge mode, so that the provider box does all the routing. Or you can keep both routing and forward ports on both, sending each port from the provider box to the WAN address of the Nimbus Router R1, and from the router to your device.

## Bridge mode on the Nimbus Router R1

### What changes in bridge mode

In bridge mode the Nimbus Router R1 stops routing and acts as a wireless access point. It still broadcasts your Wi-Fi network on 2.4 GHz and 5 GHz under one name, and its LAN ports still work, but the router in front of it hands out addresses and protects the network.

While bridge mode is on, these Nimbus Router R1 features are not available: DHCP settings and reservations, custom DNS, port forwarding and UPnP, the guest network, parental controls, device blocking and the internet connection type. Make those settings on the other router instead. Firmware updates, the Wi-Fi name, password, security mode and channel remain available in the app.

### Turning on bridge mode

1. Connect the other router to the blue WAN port of the Nimbus Router R1.

2. Make sure the Nimbus Router R1 is online with a solid white light.

3. Tap Settings, then Network, then Bridge mode.

4. Switch it on and confirm.

5. Wait until the light is solid white again, then reconnect devices if needed.

### After switching modes

The router gets a new address from the other router, and devices get new addresses too. A printer may need to be added again on your computers. Check that the Nimbus Cam C2 and Nimbus Plug P3 come back online. If they do not, unplug each one for 10 seconds.

Turn off the Wi-Fi of the other router, or give it a different name and place it on a different channel, so that the two networks do not compete. To leave bridge mode, switch it off in the same place. If the app cannot reach the router afterwards and the router stays unreachable after a restart, a factory reset returns it to normal router mode. It erases all settings.

## VPN passthrough on the Nimbus Router R1

### What passthrough means

VPN passthrough lets a VPN program on your computer or phone connect through the Nimbus Router R1 to a VPN server somewhere else, such as your employer's. The router does not run a VPN server or a VPN client of its own. You cannot use it to connect to your home network from outside, and it does not protect the traffic of all your devices with a VPN.

Passthrough for IPsec, L2TP and PPTP is on by default under Settings, then Network, then VPN passthrough. Other VPN types that use ordinary TCP or UDP connections normally work without any setting. PPTP is old and weak, so use it only if your workplace offers nothing else.

### A work VPN will not connect or keeps dropping

First check that ordinary websites load. Then confirm that the passthrough switch for your VPN type is on. Restart the computer and try again, and try a LAN cable to rule out a weak Wi-Fi signal.

Check for double NAT, which breaks some VPN types. Ask your IT department whether their VPN uses an address range that overlaps your home network, such as 192.168.50. If it does, you may connect successfully but be unable to open work resources. Change your home address range under Settings, then Network, then DHCP, or ask IT for advice.

If the same computer connects from a mobile data hotspot but not from home, note the VPN type and the error message before contacting your IT department or Nimbus support.

## IP address conflicts on the Nimbus Router R1 network

### Signs of a conflict

An IP address conflict happens when two devices use the same address. Typical signs are a warning on a computer that another device is using its address, a printer that works only some of the time, or two devices that take turns losing the connection.

### Fixing a conflict

The usual cause is a device with a manually entered address inside the range that the router hands out. Set that device back to obtain an address automatically, then create a DHCP reservation for it in the app. If it must keep a manual address, choose one below 100 in the last part, outside the default range.

A second cause is a second router or old access point that also hands out addresses. Unplug it and see whether the problem stops. If you need it as an extra access point, turn off its DHCP or set it to bridge mode, and connect it to a LAN port.

After fixing the cause, restart the router by unplugging it for 10 seconds, then restart the affected devices.

## Wi-Fi bands and channels on the Nimbus Router R1

### How one network name behaves

The Nimbus Router R1 broadcasts 2.4 GHz and 5 GHz under one network name. Each device chooses a band, usually 5 GHz when it is close to the router and 2.4 GHz when it is farther away. Some devices are slow to switch and stay on a weak band. Turning Wi-Fi off and on at the device makes it choose again.

You do not need to separate the bands to add smart devices. The Nimbus Cam C2 and Nimbus Plug P3 use only 2.4 GHz, and the app picks the right band during setup. Some older devices from other makers struggle with a combined network during setup. Moving far enough from the router that the phone uses 2.4 GHz can help.

### Choosing a channel

Under Settings, then Wi-Fi, then Channel, you can leave the channel on Auto or pick a fixed one for each band. Auto is a good starting point. In a crowded building, or if the app shows E205 for strong interference, choose a fixed channel.

On 2.4 GHz use channel 1, 6 or 11, because these do not overlap. Try each for a day and keep the one that behaves best. Channels in between overlap their neighbors and usually make things worse. Changing the channel briefly disconnects wireless devices.

Neighbors are only one source of interference on 2.4 GHz. Microwave ovens, cordless phones and baby monitors also disturb it. If drops happen only when one of these is in use, move the router or the appliance.

### 5 GHz channel behavior

5 GHz offers more channels and less crowding, but covers a smaller area and passes through walls poorly. Some 5 GHz channels are shared with radar systems. On these channels the router must listen before transmitting, so the 5 GHz signal can take about a minute to appear after a restart or channel change.

If the router detects radar on such a channel, it moves to another one, and 5 GHz devices may disconnect briefly or use 2.4 GHz for a while. This is required behavior and not a fault. If it happens often near you, choose a lower 5 GHz channel such as 36, 40, 44 or 48, which are not subject to radar checks. The channels offered depend on the rules for your region.
