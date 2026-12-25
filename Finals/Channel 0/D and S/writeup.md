# Organizer Solution — Custom — DNS fragments

## Audience

Organization

## Organization

CTF

## Difficulty

Intermediate

## Objective

Flag

## Scenario

A monitoring team noticed unusual name-resolution activity from an internal workstation.

## Investigation Steps

1. Identify related DNS activity, reconstruct the hidden sequence, and decode it.
2. Identify the traffic that belongs to the intended activity.
3. Reconstruct the hidden value in the correct order.
4. Decode the reconstructed value using Base64.
5. Verify that the recovered value matches the expected flag format.

## Wireshark Filter

```text
dns.flags.response == 0 && dns.qry.name contains "2s0iz63mxf.ctf.test"
```

## Encoding

Base64

## Final Flag

```text
L3m0n{telemetry_packet_network_2775}
```

## Organizer Reproducibility

The seed controls random choices used during challenge generation, such as decoys, protocol identifiers, fragment ordering, and the generated flag. It is not part of the participant-facing challenge.

Random seed: `804710676`

## Automated Verification

Auto-solver verified the intended PCAP recovery path.
