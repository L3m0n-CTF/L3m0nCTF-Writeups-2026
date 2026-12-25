# Garden Understory — Intended Solution

## Overview

Garden Understory is a web information-disclosure challenge. The website exposes a Git repository under `/.git/`. Its latest commit updates `curator.conf` to read the password from an environment variable, but an earlier commit still contains the credential. Logging in with the recovered details returns the challenge flag.

## Vulnerability

The web application serves the repository metadata and objects from `/.challenge-repo/.git` through the public `/.git/` route. A recursive download reconstructs enough repository data for Git to inspect the history. The latest commit message says `Remove curator password from config`; the parent commit contains the previous credential.

## Tools and prerequisites

- A browser
- `wget` with recursive download support
- Git
- A running Garden Understory instance

## Intended solution

Replace `TARGET` with the challenge host, including its scheme and port if needed. Download the exposed repository into a clean working directory:

```sh
mkdir garden-download
cd garden-download
wget -r -l inf http://TARGET/.git/
# Wget creates a folder named after the target host.
# For http://localhost:5001, enter it with:
cd localhost:5001
```

For another target, substitute the host-named folder Wget created. That folder should contain `.git`. Run Git commands from this directory, not from inside `.git`:

```sh
git status
git log --oneline
```

`git status` reports the tracked working-tree files as deleted because the recursive download retrieved the repository metadata, not the website’s source working tree. The history includes the latest commit `Remove curator password from config` and its parent `Add skeleton admin panel`. Check out the earlier commit (use the hash shown by `git log`):

```sh
git checkout f764615
ls
cat curator.conf
```

The recovered configuration gives username `head_curator` and the password `h34dcur470r@123gm41lc0m`. Open the challenge’s Login page and enter those credentials. A successful login displays the flag.

## Clues

The site copy refers to changes building on what came before, seasonal notes, and keeping records through the seasons. These are thematic hints to investigate older versions of the site. The About copy mentions Git once.

## Flag

```text
L3m0n{7#3_@dm1np@n31_p@55w0rd_15_13@k3d}
```
