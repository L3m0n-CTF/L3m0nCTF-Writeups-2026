# Bottomless Pitcher - Writeup

**Category:** web - SQL injection (fully blind, boolean-based, WAF bypass)
**Difficulty:** Hard

## 1. Recon

The app is an order tracker: punch in an order ID, get back one of two
fixed messages - "Order located..." or "No matching order found."
There's also `/api/order/<id>`, a JSON endpoint that looks like it
might be a second way in.

Try a single quote:

```
?order='
```

No error page - there's no error page at all, ever. But a *valid*
order ID (`ORD-1001`) flips from "located" to "not found" once you add
the quote, which tells you the quote is doing something to the query.
This is fully blind: the only signal available anywhere in the app is
which of the two fixed strings comes back.

## 2. Hit the denylist

The obvious next move:

```
?order=' UNION SELECT 1-- -
```

```
Nice try. That input isn't allowed.
```

Blocked. Probing individual pieces of that payload (binary-search
style, cutting it down until you find exactly what trips the filter)
reveals the denylist blocks, case-insensitively: `union`, `sleep`,
`benchmark`, `information_schema`, a literal space, `=`, and `--`.
None of these turn out to be necessary.

## 3. Build a payload that survives the filter

- **No spaces** -> use `/**/` (a SQLite block comment) as a
  zero-width token separator everywhere a space would normally go.
- **No `=`** -> use `LIKE` for equality-flavored checks, `<` for
  ordering comparisons.
- **No `--`** -> don't comment out the trailing quote the app appends
  after your input; instead, balance your own quotes so the trailing
  quote closes a string you deliberately left open.

Working shape:

```
x'/**/OR/**/(<condition>)/**/OR/**/id/**/LIKE/**/'
```

Dropped into `... WHERE id = '<THIS>'`, it becomes
`id = 'x' OR (<condition>) OR id LIKE ''` - true for every row exactly
when `<condition>` is true, false otherwise (no real order has id
`'x'` or an empty id). Confirm the oracle works:

```
condition = '1'<'2'   -> "Order located"   (true)
condition = '2'<'1'   -> "No matching order found"   (false)
```

Clean two-state boolean oracle, no `=` anywhere.

## 4. Enumerate the schema blindly

`sqlite_master` isn't blocked. Using the same boolean payload, check
table names one character at a time (binary search per character -
see step 5). This turns up six tables: `orders`, `promo_codes`
(both expected), and four more: `flags`, `audit_log_archive`,
`cache_snapshot_v2`, `sys_metrics_cache`.

## 5. Extract blind, one character at a time

For a single character at position `p` of some table's payload
column:

```
'<boundary>'<(SELECT/**/substr(payload,p,1)/**/FROM/**/<table>/**/WHERE/**/<key>)
```

SQLite compares text byte-wise, and the alphabet
`0123456789_abcdefghijklmnopqrstuvwxyz` is already in ascending ASCII
order (digits, then `_`, then lowercase letters), so a plain binary
search using only `<` recovers the exact character in a handful of
requests - **as long as the comparison is `boundary < actual_char`,
not the other way around**. Flip that and the search consistently
lands one character off from the truth (a real bug caught while
building this challenge - see the main README).

The flag is leetspeak this time, not fixed-length hex, so there's an
extra step: find the total length first with the same trick, applied
to `length(payload)` instead of a character:

```
<N> < (SELECT length(payload) FROM <table> WHERE <key>)
```

## 6. Sort the real flag from the decoys

Doing this against each of the four unexpected tables (plus checking
the page source and the `/health` response header) turns up **six**
flag-shaped strings. Only one is real:

| Source | Value shape | Real? |
|---|---|---|
| HTML comment on `/` | `L3m0n{c0mm3nts_4r3nt_fl4gs}` | no |
| `X-Ops-Token` header on `/health` | `L3m0n{h34d3rs_h1d3_n0th1ng}` | no |
| `flags` table (the obvious trap) | `L3m0n{t00_34sy_t0_b3_r34l}` | no |
| `audit_log_archive` table | `L3m0n{4rch1v3d_n0t_4ct1v3}` | no |
| `cache_snapshot_v2` table | `L3m0n{c4ch3d_c0p13s_l13}` | no |
| `sys_metrics_cache` table | `L3m0n{bl1nd_squ33z3_burns_t0k3ns_f0r3v3r}` | **yes** |

Nothing about `sys_metrics_cache` looks flag-related - no `label`
column, no table named anything like "flag" or "secret". The only way
to know it's the real one is that it's the one whose contents keep
checking out as you extract them, and - in a real CTF - the only one
that the scoring server actually accepts.

## 7. Respect the rate limit

The app caps each IP at 40 requests / 10 seconds (429 otherwise). A
tight unthrottled loop stalls out constantly; back off and retry on
429 and it's a non-issue.

## Automating it

`solve/solve.py` does everything above against a live instance -
denylist/oracle sanity checks, blind length discovery, then
per-character binary search:

```
python solve/solve.py http://<HOST>:<PORT>
```

## Included Solver

- [solve.py](solve.py)
