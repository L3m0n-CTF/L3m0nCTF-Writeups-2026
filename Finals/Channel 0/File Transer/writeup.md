# Organizer Solution — Custom — FTP transfer

## Audience

Organization

## Organization

CTF

## Difficulty

Intermediate

## Objective

Flag

## Scenario

A workstation retrieved a telemetry report from an internal FTP service.

## Investigation Steps

1. Inspect the FTP control and data activity.
2. Identify the traffic that belongs to the intended activity.
3. Reconstruct the hidden value in the correct order.
4. Decode the reconstructed value using Base32.
5. Verify that the recovered value matches the expected flag format.

## Wireshark Filter

```text
ftp || tcp.port == 50000
```

## Encoding

Base32

## Final Flag

```text
L3m0n{network_packet_signal_3156}
```

## Organizer Reproducibility

The seed controls random choices used during challenge generation, such as decoys, protocol identifiers, fragment ordering, and the generated flag. It is not part of the participant-facing challenge.

Random seed: `804710676`

## Automated Verification

Skipped: no automated solver for this challenge type.
