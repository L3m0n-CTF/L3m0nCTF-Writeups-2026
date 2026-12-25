# Organizer Solution — Custom — TCP stream reassembly

## Audience

Organization

## Organization

CTF

## Difficulty

Intermediate

## Objective

Flag

## Scenario

A workstation sent a fragmented configuration export to an internal service.

## Investigation Steps

1. Follow the TCP stream and reassemble the client payload.
2. Identify the traffic that belongs to the intended activity.
3. Reconstruct the hidden value in the correct order.
4. Decode the reconstructed value using Hex.
5. Verify that the recovered value matches the expected flag format.

## Wireshark Filter

```text
tcp.port == 30483
```

## Encoding

Hex

## Final Flag

```text
L3m0n{capture_network_signal_2825}
```

## Organizer Reproducibility

The seed controls random choices used during challenge generation, such as decoys, protocol identifiers, fragment ordering, and the generated flag. It is not part of the participant-facing challenge.

Random seed: `804710676`

## Automated Verification

Skipped: no automated solver for this challenge type.
