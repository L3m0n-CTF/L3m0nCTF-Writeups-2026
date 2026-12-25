# Organizer Solution — Custom — SMTP email

## Audience

Organization

## Organization

CTF

## Difficulty

Intermediate

## Objective

Flag

## Scenario

An internal monitoring service sent a system report by email.

## Investigation Steps

1. Follow the SMTP TCP stream and inspect the email body.
2. Identify the traffic that belongs to the intended activity.
3. Reconstruct the hidden value in the correct order.
4. Decode the reconstructed value using Hex.
5. Verify that the recovered value matches the expected flag format.

## Wireshark Filter

```text
smtp
```

## Encoding

Hex

## Final Flag

```text
L3m0n{telemetry_trace_capture_8538}
```

## Organizer Reproducibility

The seed controls random choices used during challenge generation, such as decoys, protocol identifiers, fragment ordering, and the generated flag. It is not part of the participant-facing challenge.

Random seed: `804710676`

## Automated Verification

Skipped: no automated solver for this challenge type.
