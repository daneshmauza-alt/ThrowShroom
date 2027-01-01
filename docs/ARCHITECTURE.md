# Project architecture

## Source of truth

The existing root-level Luau files and `default.project.json` remain authoritative.
No framework, package dependency, alternate gameplay implementation, or unsafe asset import was added.

## Voxel Canyon map

Rojo loads `VoxelCanyon.model.json` into `Workspace.World`. To regenerate it from the source Blender scene, run this from the repository root with Blender 4.3 or newer:

```sh
blender -b --factory-startup --disable-autoexec VoxelCanyon_Realms.blend --python-exit-code 1 --python scripts/import_voxel_canyon.py
```

The source `.blend` is a separate input. The generated map keeps the 14 regions, courtyard, lagoon, props and sign text. It uses anchored Parts, simplified terrain and decorative blocks, and Roblox text for signs. Blender lighting and cameras stay in the source scene. The older Day 4 map files are historical inputs.

The new map provides the starter pad and spawn. The five additional habitats in `AnimalConfig.luau` sit along the canyon floor. `lune run test.luau` checks ground coverage for all pads, gardens and animal spawn points.

## Runtime ownership

- `DayOne.server.luau`: existing world, server-timed charge, pad checks, projectile,
  3-stud rabbit hit test, 2-second respawn, miss refund, isolated VFX calls.
- `CollectionService.luau`: sole DataStoreService owner. Handles joins, leave,
  autosave, shutdown, operation completion signals and replicated display attributes.
- `ProfileStore.luau`: backend-injected coordinator. Owns serialized operations,
  retries, in-memory authoritative counters, revisions and target claims.
- `ProfileData.luau`: pure validation, explicit migration, copying and atomic
  claim/save transforms. UpdateAsync callbacks never yield or grant rewards.
- `DataConfig.luau`: server-only store names and timing constants.
- `ThrowRules.luau`: unchanged Day 2 constants and pure targeting rules.
- `Throw.client.luau`: existing input, prediction marker, camera and HUD; gated
  during unsafe data states and while the collection window is open.
- `CollectionUI.model.json`: authored, editable StarterGui shell.
- `Collection.client.luau`: event-driven collection counters, status, focus and tweens.
  Rabbit viewport clones existing game art. No external icon IDs are fabricated.

## Trust boundary

The client sends only start/cancel/release and an aim vector through `Lempar`.
There is no reward remote, client count payload, client target ID, or client save request.
The server captures the current target generation before flight; at impact it checks
generation identity, radius, availability and safe profile ownership. Claim and increment
do not yield. The existing model is mutated only after the reward is accepted.

Only display state is replicated: `KelinciBriar`, `DataReady`, `CollectionState`.
Client `CollectionOpen` controls local UI/input only and is not trusted by the server.
Session tokens, full profiles, statistics and backend errors remain server-only.

## Storage

Key: `Player_<UserId>`. Production store: `ThrowShroom_Collection_v1`.
Studio store: `ThrowShroom_Collection_DEV_v1`. Metadata and associated UserIds are preserved.
Schema version changes must migrate within the same store rather than rename the store.
Future animal counters remain in the Collection dictionary.

An UpdateAsync claim writes a unique per-join owner token with a 240-second lease.
Every 60–70 seconds, the service saves/renews, including idle profiles so locks stay live.
Snapshots carry revisions; rewards arriving during an autosave remain pending.
All saves check ownership and lease expiry inside the atomic callback.
Leave/shutdown sets closing before waiting for pending operations, then writes latest
data and releases ownership together. Completion signals synchronize operations;
timers only bound waits or schedule retry/autosave/respawn.

Save error blocks new rewards until a confirmed recovery. Session loss requires rejoin.
Failed load never creates an in-memory writable default profile. Corrupt or unknown
future schemas are rejected unchanged. A missing key alone creates a new zero profile.

## Verification

`lune run test.luau` runs throw checks, compilation, mock persistence and integration tests.
`selene.toml` enables the Roblox standard library for shipping code lint.
Actual DataStore transport, BindableEvent scheduling, rendered UI and touch hardware
still require Studio and published test-experience verification.
