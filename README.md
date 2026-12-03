# CollisionHook

CollisionHook is a SourceMod extension that lets plugins inspect and override
entity collision decisions in Source engine games. Use it to implement custom
collision rules for players, physics props, or entities created by your plugin,
without changing their collision groups globally.

## Installation

1. Download the archive for your server's operating system and SourceMod version
   (1.12 or 1.13) from [Releases](https://github.com/voided/CollisionHook/releases).
2. Extract the archive into your game directory (for example, `tf/` on a TF2
   server) so its `addons/` directory merges with the existing SourceMod
   installation. Keep `addons/sourcemod/gamedata/collisionhook.txt` paired with the extension
   binary when upgrading.
3. Compile and load a plugin that includes CollisionHook. Restart the server or
   change the map after the extension loads so the physics solver can be hooked.
   Use `sm exts list` in the server console to verify that CollisionHook loaded.

Packages contain both supported server architectures. SourceMod automatically
selects the x86 or x64 extension; match that architecture to the server process,
not to the operating system. Metamod:Source 1.12 is required.

## Using CollisionHook in a plugin

Add `#include <collisionhook>` to your SourcePawn plugin. The include is
provided in `addons/sourcemod/scripting/include/` in every release.

Two forwards are available:

| Forward | When it runs |
| --- | --- |
| `CH_ShouldCollide(int ent1, int ent2, bool &result)` | VPhysics collision checks between entities. |
| `CH_PassFilter(int ent1, int ent2, bool &result)` | Collision checks made by traces that use the server entity filter. |

Both forwards receive the engine's original decision in `result`. Return
`Plugin_Continue` to keep it. To override it, set `result` to `false` to reject
the collision or exclude an entity from the filter (or `true` to allow the check
to pass), and return
`Plugin_Changed`, `Plugin_Handled`, or `Plugin_Stop`.

For example, the following rule prevents VPhysics collisions between two
specific entities. Call `IgnorePhysicsCollision` from your plugin once those
entities have been spawned.

```sourcepawn
#include <sourcemod>
#include <collisionhook>

int g_First = INVALID_ENT_REFERENCE;
int g_Second = INVALID_ENT_REFERENCE;

stock void IgnorePhysicsCollision(int entityA, int entityB)
{
    g_First = EntIndexToEntRef(entityA);
    g_Second = EntIndexToEntRef(entityB);
}

public Action CH_ShouldCollide(int ent1, int ent2, bool &result)
{
    int first = EntRefToEntIndex(g_First);
    int second = EntRefToEntIndex(g_Second);

    if (first == INVALID_ENT_REFERENCE || second == INVALID_ENT_REFERENCE)
        return Plugin_Continue;

    ent1 = EntRefToEntIndex(ent1);
    ent2 = EntRefToEntIndex(ent2);

    if ((ent1 == first && ent2 == second) ||
        (ent1 == second && ent2 == first))
    {
        result = false;
        return Plugin_Changed;
    }

    return Plugin_Continue;
}
```

- Use the same return-value pattern in `CH_PassFilter` to implement a rule for
  filtered traces. This can affect movement, weapon traces, and other game
  systems; apply the rule only to entities you intend to affect.
- Entity arguments can be indexes or entity references. Normalize them with
  `EntRefToEntIndex` when you need an index, and use entity references for
  long-lived state so a reused entity slot does not match the old rule.
- Both forwards run only on the game thread. Keep them fast: particularly
  `CH_PassFilter`, which can run many times per player in a single frame.

[SourcePawn API reference (`collisionhook.inc`)](sourcemod/scripting/include/collisionhook.inc)

## Supported games

| Engine | Linux and Windows |
| --- | --- |
| Team Fortress 2 | x86, x64 |
| Counter-Strike: Source | x86, x64 |
| Day of Defeat: Source | x86, x64 |
| Half-Life 2: Deathmatch | x86, x64 |
| Left 4 Dead | x86 |
| Left 4 Dead 2 | x86 |
| Source SDK 2013 | x86 |
| Counter-Strike: Global Offensive (legacy dedicated server) | x86 |

Source SDK 2013 mods with different server binaries may require their own
gamedata signatures. The SourceMod 1.13 package targets extension API 11; older
1.13 development builds supporting only API 9 need an upgrade.

## Building from source

Use AMBuild 2.2, a C++17 compiler (Clang 18 or newer on Linux), the matching
HL2SDK branches, Metamod:Source `1.12-dev`, and the matching SourceMod branch
(`1.12-dev` or `master`). Initialize SourceMod's `hl2sdk-manifests`,
`public/amtl`, `public/safetyhook`, and `sourcepawn` submodules before configuring.

The [build workflow](.github/workflows/ci.yml) shows the dependency setup and
build commands for both operating systems. Set `--version MAJOR.MINOR.PATCH[.BUILD]`
to override the version reported by the extension. Linux CI uses Clang 22 and verifies
that C++ runtime symbols are not exported by the extensions. To run the same
check locally, use `python buildbot/verify_linux_symbols.py build/package`.

[AlliedModders forum thread](https://forums.alliedmods.net/showthread.php?t=197815)
