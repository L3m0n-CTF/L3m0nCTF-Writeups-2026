# Media_box

**Category** ESP32

**Difficulty label in the board export** Medium

A living-room media box exposes a UPnP "renderer" on the network: SSDP
  discovery, XML description, SOAP control (AVTransport). The SetAVTransportURI
  action accepts a URL... and goes and FETCHES it itself, server-side, without
  looking at where it points. Behind the box runs a small media library service
  bound to 127.0.0.1, invisible from the network. Turn the renderer into your
  pivot toward that local loop and recover the flag.

  By Espilon.

[Solution](writeup.md).
