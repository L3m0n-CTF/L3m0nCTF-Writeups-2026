# Sour Search - Writeup

**Category:** web - SQL injection (error-based UNION)
**Difficulty:** Easy

## 1. Recon

The app is a single search box: type part of a lemonade flavor name,
get back matching rows (name, description, price). No login, no other
visible functionality.

Try a single quote in the search box:

```
http://<HOST>:<PORT>/?q='
```

The page comes back with a red error box:

```
Error: unrecognized token: "'"
```

That's a raw SQLite error reflected straight onto the page - the
input reaches a SQL query unescaped, and errors aren't hidden. This is
classic error-based SQL injection territory.

## 2. Find the column count

The query is clearly something like
`SELECT ... FROM flavors WHERE name LIKE '%<input>%'`. To use `UNION
SELECT` we first need to match its column count. Binary-search it with
`ORDER BY`:

```
?q=' ORDER BY 5-- -   -> errors (too many columns)
?q=' ORDER BY 4-- -   -> no error
```

Four columns.

## 3. Confirm UNION works

```
?q=' UNION SELECT 1,2,3,4-- -
```

No error, and an extra row with `1`, `2`, `3`, `4` shows up in the
results table. We can inject arbitrary values into all four columns.

## 4. Enumerate the schema

Nothing in the UI mentions any table other than the flavors list. Ask
SQLite directly:

```
?q=' UNION SELECT 1,name,sql,4 FROM sqlite_master WHERE type='table'-- -
```

The results table now includes two extra rows: `flavors` (the table
we already knew about) and `secret_vault` - never linked from
anywhere in the app.

## 5. Dump the vault

```
?q=' UNION SELECT 1,label,value,4 FROM secret_vault-- -
```

The "Description" column of the extra row is the flag:

```
L3m0n{uni0n_s3l3ct_my_s3cr3ts}
```

## Why this isn't just quote-breakout

There's no login form to bypass with `' OR '1'='1`. Getting the flag
here requires actually working through the UNION-based technique:
column-count discovery, a UNION probe, schema enumeration, then a
targeted dump - each step depends on the previous one's result. That's
what makes it a genuine (if introductory) SQLi exercise rather than a
one-liner.

## Automating it

`solve/solve.py` does exactly the steps above against a live instance:

```
python solve/solve.py http://<HOST>:<PORT>
```

## Included Solver

- [solve.py](solve.py)
