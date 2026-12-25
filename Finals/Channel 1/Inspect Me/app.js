// L3m0n Corp internal portal — build 9f2a1c
console.log("%cL3m0n Corp Portal", "font-size:18px;font-weight:bold;color:#f4c430;");
console.log("Portal is disabled while we finish migrating auth. -dev");

// leftover debug token from the staging config, forgot to strip it -_-
const _dbgToken = "TDNtMG57MjMyYmQ1Y2Y0ZjA4YjA3YTRiY2QxOTI1Yzk3NDYyNjN9";

function initPortal() {
  document.title = "L3m0n Corp — Employee Portal";
}
document.addEventListener("DOMContentLoaded", initPortal);
