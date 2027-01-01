# Day 3 — Permanent collection

## Scope and status

Implemented server-side persistence and collection UI directly in the Day 2 project.
No publish, deployment, monetization, Git commit, dependency, Forest Pack import, or
change to Day 2 distance/charge/radius/respawn constants occurred.

Baseline Day 2 tests, all four original script compilation checks, and a baseline
Rojo build passed before editing. Source inspection confirmed 3-stud hit radius,
miss refund, original-model mutation, 2-second respawn, server-side single claim,
touch ownership matching, and pcall-isolated VFX. These are not runtime test results.

## Schema

```lua
{
    SchemaVersion = 1,
    Collection = { BriarRabbit = 0 },
    Statistics = { TotalSuccessfulThrows = 0 },
    LastSavedAt = 0,
    Session = { Owner = "unique-per-join", ExpiresAt = 0 }, -- absent after release
    LastOperation = "owner:sequence" -- idempotent release-response recovery
}
```

Counters must be nonnegative finite exact integers below 2^53. Invalid data is
rejected, not clamped or silently reset. The explicit legacy shape `{KelinciBriar=N}`
migrates to version 1. Day 2 itself never saved to a DataStore, so old session-only
collections cannot be recovered after those sessions ended.

## Safety behavior

- `UpdateAsync` only; no blind `SetAsync` or retry-sensitive increment requests.
- Four attempts with exponential backoff (1, 2, 4 seconds plus jitter), budget check
  and 20-second operation deadline checked before each call.
- 240-second lease; autosave/renew every 60–70 seconds, including clean profiles.
- One operation per profile. Leave/shutdown waits for actual completion signals.
- Shutdown fans out profile flushes with a shared 25-second wait deadline.
- Failed final saves retain in-memory data and lease for later retry until expiry.
- Owner tokens differ for every join, including rejoins to the same server.
- Snapshot revision tracking preserves rewards granted during a pending autosave.
- A committed write with a lost response can retry safely. Release retries reuse
  the same operation token even across separate retry batches.
- Failure states block new collection grants and tell the player to wait/rejoin.
- Empty Meadow and already-claimed targets cannot reward. Projectiles also cannot
  collect the replacement generation of a rabbit they were not launched against.

## UI

Editable cream window, wooden border, leafy-green collection button and orange close
button. Card uses an existing rabbit model in a ViewportFrame, not a new logo/icon.
Counter/status changes are event-driven. Button feedback and open/close fades are
interruptible and honor reduced motion. Core UI safe insets and bounded panel sizes
support narrow layouts; throw input is cancelled while the window is open.

The downloaded kit provides generic currency/egg icons, not a Briar rabbit icon;
its full shop controller was deliberately not imported. References were searched,
but the image tool could not display them; no visual comparison is claimed.

## Automated verification

- `lune run test.luau`: original throw regression checks; compile all nine shipping
  Luau files; 15 mock persistence cases; collection integration and layout bounds.
- Mock cases cover returning player, separate players/targets, same-target race,
  duplicate grants, load/save failure, immediate-leave flush, overlap/shutdown
  sequencing, session conflict/takeover, migration, corrupt data, retries, rewards
  during autosave, and ambiguous release responses.
- Race cases use controlled reentrant backend hooks and repeated callbacks, not
  arbitrary sleep-based synchronization. They do not simulate Roblox network transport.
- Layout arithmetic checks 320x568, 568x320, 768x1024 and 1280x720 bounds, not text rendering.
- Shipping code Selene: zero errors/warnings. StyLua checks changed Luau files.
- Rojo build target: `DayThree.rbxlx`. Previous DayOne/DayTwo builds are preserved.

## Manual Studio and test-experience checklist — UNTESTED

1. Open the Day 3 build in Studio. Confirm all scripts and CollectionUI exist.
2. Use a separate test experience. Enable Studio API access only there; never enable
   Studio access on a live production experience. Studio uses the DEV store name.
3. With API access disabled, verify load error, no collection rewards, no zero overwrite.
4. With access enabled, join fresh; verify zero, harvest, hit +1, miss refund, and VFX.
5. Hit once and leave immediately. Rejoin; verify exact retained count and throw statistic.
6. Open/close Collection repeatedly; verify live count, saved/pending/saving/error text.
7. Run two clients: aim at the same rabbit together; combined reward must equal one.
8. Separate-target concurrency is covered in the pure harness. The shipping world
   still has only one rabbit spawn; do not add extra world content just for this test.
9. Stop during a pending autosave; inspect final stored count and released session.
10. In an authorized published test experience, rapidly rejoin across two servers;
    verify conflict blocks rewards and old server cannot overwrite newer progress.
11. Simulate throttling/outage; verify bounded retry logs, paused rewards and recovery.
12. Use Device Simulator: phone portrait/landscape, tablet, desktop, gamepad. Check
    wrapping, safe areas, status readability, close focus, button feedback, touch
    ownership, charge cancellation, and character respawn without duplicate screens.
13. Confirm actual output errors, VFX placement, mobile frame/memory cost and lease
    recovery after server termination. No human playtest or profiler result exists yet.

## Known limits and operational risk

No remote storage system can guarantee saving during a total backend outage or a
hard server crash. Rewards after the last confirmed autosave can be lost; pending UI
does not label them saved. Lease takeover intentionally rejects the stale server's
unsaved snapshot instead of risking newer data. A crashed owner can block rejoin
for up to 240 seconds. Roblox may keep an individual UpdateAsync in flight longer
than the local deadline; code bounds retries/waits, not the platform's network call.

Production DataStore round-trip, actual multi-server concurrency, shutdown callbacks,
rendered UI, gamepad hardware, touch hardware and mobile performance remain UNTESTED.
The success criterion is implemented and mock-tested, not proven in a published game.

See `docs/ARCHITECTURE.md` for ownership, storage names and trust boundaries.
