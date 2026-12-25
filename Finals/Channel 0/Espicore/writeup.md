# Writeup - EspiCore (`espicore`)

**Category: `ot-proto` | Difficulty: `hard` | Author: Espilon - @Eun0us**

## Summary

A SCADA server "EspiCore OPC-UA" exposes an **OPC Unified Architecture**
(IEC 62541) endpoint over `TCP/4840`. It is deployed **without hardening**: its
single endpoint tolerates both the **SecurityPolicy `#None`** (no encryption, no
signature, no certificate) **and** the **AnonymousIdentityToken**. In other
words, a **plaintext anonymous** session is accepted - and it can read the
`Value` attribute of a vendor diagnostic Node `ns=2;s=MfgDiag` that should never
have been exposed without strong authentication.

The flaw is clear-cut and documented. The real difficulty of the challenge is
the **OPC-UA binary serialization**: there is no client provided, all the UA
encoding (NodeId, ExtensionObject, Variant, DataValue, UA-TCP/Secure Channel
headers) is forged by hand, little-endian end to end.

## The stack to build

Binary OPC-UA stacks three layers inside the TCP flow:

1. **UA-TCP** (Part 6): each message starts with `MessageType` (3 ASCII bytes)
   + `ChunkType` (1 byte) + `MessageSize` (`UInt32` LE, total size). A `HEL` ->
   `ACK` handshake precedes any channel.
2. **Secure Conversation**: `OpenSecureChannel` (`OPN` message, *asymmetric*
   security header) then the application services (`MSG`, *symmetric* security
   header). In **SecurityPolicy `#None`** there is no signature, no padding, no
   encryption: after the `SequenceHeader`, the body is in the clear.
3. **Session + service**: `CreateSession` -> `ActivateSession` -> service calls
   (`Read`, `GetEndpoints`, ...).

Each service body starts with a `TypeId` (binary-encoding NodeId, `ns=0`) that
identifies the message.

## Solution chain

### 1. `HEL` -> `ACK`

Open `TCP/4840`, send `HELF` (ProtocolVersion, buffer sizes,
`EndpointUrl = "opc.tcp://<host>:4840/EspiCore"`), receive `ACKF`. Without this
handshake, any `OPN` is refused with an `ERRF`.

### 2. `OpenSecureChannel` (`OPN`, `#None`)

Send an `OPNF`: `SecureChannelId = 0`, `SecurityPolicyUri =
"http://opcfoundation.org/UA/SecurityPolicy#None"`, `SenderCertificate` and
`ReceiverCertificateThumbprint` null, `SequenceHeader`, then the
`OpenSecureChannelRequest` body (TypeId `i=446`) with `RequestType = Issue (0)`
and `SecurityMode = None (1)`. The response (`i=449`) returns the
`SecureChannelId` and a `ChannelSecurityToken` (`ChannelId`, `TokenId`) - to put
back in the symmetric header of the following `MSG`s. No crypto: the body is in
the clear.

### 3. `CreateSession` (`MSG`, `i=459`)

Send a `CreateSessionRequest` (RequestHeader with null `AuthenticationToken`,
`ClientDescription`, `EndpointUrl`, `ClientNonce`, ...). The response (`i=462`)
returns the `SessionId` and, above all, the **`AuthenticationToken`** (an opaque
NodeId): this is the token to place in the `RequestHeader` of all following
requests.

### 4. `ActivateSession` with an `AnonymousIdentityToken` (`MSG`, `i=465`)

This is **the core of the flaw**. We send an `ActivateSessionRequest` whose
`UserIdentityToken` is an `ExtensionObject`:

```
TypeId   = NodeId FourByte i=321   (AnonymousIdentityToken_Encoding_DefaultBinary)
Encoding = 0x01                    (ByteString body)
Body     = ByteString( String PolicyId = "anonymous" )
```

`ClientSignature` null (algorithm and signature null, since `#None`). The server
**accepts the anonymous token** and replies `ActivateSessionResponse` (`i=468`,
`ServiceResult = Good`). The session is activated - without any secret.

### 5. `Read` of the diagnostic Node `Value` attribute (`MSG`, `i=631`)

We send a `ReadRequest` (RequestHeader with the activated session's
`AuthenticationToken`) whose `NodesToRead` contains a single `ReadValueId`:

```
NodeId       = NodeId String: encoding 0x03, ns=2, "MfgDiag"
AttributeId  = 13   (Value)
IndexRange   = null
DataEncoding = QualifiedName null
```

The response (`i=634`) carries an array of one `DataValue`, whose bit 0
(`Value` present) wraps a **Variant String** (`EncodingMask = 12`): `Int32`
length + UTF-8 bytes.

### 6. Decode -> flag

Read the exact length of the Variant String and decode the bytes: the flag. The
content **is** the flag; decoding is deterministic and without truncation (the
length is self-describing), because the whole difficulty was the binary UA
stack, not an obfuscation.

## Non-guessable discovery

The NodeId `ns=2;s=MfgDiag` is documented in the handout datasheet
(`EspiCore_OPCUA_nodes.md`), the same way a register address would be. On top of
that, a `GetEndpoints` (callable **without a session**, on the `#None` channel)
confirms the `SecurityPolicy #None` and the `UserTokenPolicy Anonymous`
(`PolicyId "anonymous"`). No blind bruteforce.

## What gates, what does not

- **What gates**: the `Read` requires an **activated** session. Without a token,
  with an unknown token, or on a session that is created but not activated, the
  server replies a `ServiceFault` (`BadSessionIdInvalid 0x80250000` /
  `BadSessionNotActivated 0x80260000`) and never returns the Node.
- **What does not gate** (the intended flaw): `ActivateSession` accepts an
  `AnonymousIdentityToken`, and the channel accepts `#None`. There is therefore
  no real proof of identity; the barrier is **structural** (building the UA
  stack), not an authentication.

## Lesson

A hardened OPC-UA deployment would never expose a diagnostic Node behind a
`#None` + `Anonymous` endpoint: sensitive Nodes would require `SignAndEncrypt`
and a user identity (username / x509). Accepting both `#None` and the anonymous
token, on an endpoint that serves reserved data, is a classic misconfiguration
of industrial gateways.

## Running the reference solver

```sh
FLAG="$(cat flag.txt)" deploy/run-local.sh 4840
python3 solve/solve.py 127.0.0.1 4840
# -> L3m0n{...}
```

The solver (`solve/solve.py`) reimplements in **pure stdlib** the binary UA
encoder/decoder and chains steps 1 -> 6, then extracts the flag.

*Challenge by Espilon.*

## Included Solver

- [solve.py](solve.py)
