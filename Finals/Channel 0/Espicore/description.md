# Espicore

**Category** ESP32

**Difficulty label in the board export** Medium

A SCADA server "EspiCore OPC-UA" exposes an OPC-UA (OPC Unified Architecture)
  endpoint over TCP/4840. It is deployed without hardening: the endpoint
  tolerates SecurityPolicy #None (no encryption, no signature) AND the
  AnonymousIdentityToken. In other words, a plaintext anonymous session is
  accepted -- and it can read the Value attribute of a factory diagnostic Node
  that should never have been exposed without strong authentication.

  There is no embedded OPC-UA client: all the UA binary encoding is forged by
  hand in stdlib. Build the UA-TCP stack (HEL/ACK), open a secure channel
  (OpenSecureChannel, SecurityPolicy #None), create then activate a session with
  an AnonymousIdentityToken, and read the Value attribute (13) of Node
  ns=2;s=MfgDiag. The difficulty is not the flaw -- it is clear-cut -- but the
  OPC-UA binary serialization: NodeId, ExpandedNodeId, ExtensionObject, Variant.

  By Espilon.

[Solution](writeup.md).
