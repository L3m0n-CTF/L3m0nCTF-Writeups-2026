# Organizer Solution — Custom — ICMP payload fragments

## Audience

Organization

## Organization

CTF

## Difficulty

Intermediate

## Objective

Flag

## Scenario

A device-health monitor observed several ICMP echo requests from an internal workstation.

## Investigation Steps

1. Identify related telemetry traffic, reconstruct its sequence, and decode it.
2. Identify the traffic that belongs to the intended activity.
3. Reconstruct the hidden value in the correct order.
4. Decode the reconstructed value using Base64.
5. Verify that the recovered value matches the expected flag format.

## Wireshark Filter

```text
icmp.type == 8
```

## Encoding

Base64

## Final Flag

```text
L3m0n{telemetry_packet_trace_8979}
```

## Organizer Reproducibility

The seed controls random choices used during challenge generation, such as decoys, protocol identifiers, fragment ordering, and the generated flag. It is not part of the participant-facing challenge.

Random seed: `804710676`

## Automated Verification

Auto-solver verified the intended PCAP recovery path.
