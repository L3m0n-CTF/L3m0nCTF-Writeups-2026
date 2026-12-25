# Writeup — Inspect Me

## Overview
Pretty straightforward web challenge. The flag is hidden in a JavaScript file linked from the page.

## How I solved it

First thing I did was right-click → View Source on the page. There's a comment in the HTML that looks suspicious — some `build-id: 9f2a1c` thing — but that's a red herring. Don't waste time on that.

The real clue is in `app.js`, which is loaded at the bottom of the page. You can find it either through the source or by checking the Network tab in DevTools (F12).

Inside `app.js`, there's a debug token left behind:

```js
const _dbgToken = "TDNtMG57MjMyYmQ1Y2Y0ZjA4YjA3YTRiY2QxOTI1Yzk3NDYyNjN9";
```

That's clearly Base64 — the `=` padding at the end is a giveaway (though this one doesn't have padding, the character set gives it away). Decoding it:

```
echo "TDNtMG57MjMyYmQ1Y2Y0ZjA4YjA3YTRiY2QxOTI1Yzk3NDYyNjN9" | base64 -d
```

And we get the flag.

## Flag
```
L3m0n{232bd5cf4f08b07a4bcd1925c9746263}
```

## Skills tested
- View source / DevTools
- Inspecting linked JS files
- Base64 decoding

The bundled [solve.py](solve.py) reads [app.js](app.js).
