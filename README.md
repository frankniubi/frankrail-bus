# frankrail-bus

Bus vehicles for MTR 4.0.x (Minecraft 1.20.1, Fabric) in one client-side, resources-only jar. The server does not need it: it only
stores the vehicle ids.

| id | vehicle | source, licence |
|---|---|---|
| `yutong_zk6108` | Yutong ZK6108HGH city bus, 11 m, right-hand doors | Buses4MC 1.0.1, CC-BY-SA-4.0 |
| `kia_granbird_gen2_*`, `kia_granbird_gen3_*` | Kia Granbird coach, 13 m, 6 liveries | Kia Granbird 3.0, GPL-3.0-or-later |

Build: `python -I build.py` → `build/libs/frankrail-bus-<version>.jar`. `sources/` holds the two unmodified downloads.

## Using them
All vehicles in this pack use the `BUS` transport mode (`TransportMode.BUS`) and are controlled via the independent **Bus Dashboard** (`mtr:bus_dashboard`) with **Bus Nodes** (`mtr:bus_node`):
- Place **Bus Nodes** (`mtr:bus_node`) along roads and connect them with standard MTR rail connectors, platform connectors (bus stops), and siding connectors (bus depot bays). Bus tracks default to hidden on roads so no steel rails appear unless you hold a rail tool or assign a custom style.
- Use the **Bus Dashboard** (`mtr:bus_dashboard`) to manage Bus routes (with `Bus` / `Minibus` / `Express Bus` route types), Bus depots, Bus sidings (at least 11 m for Yutong or 13 m for Granbird), and Bus stop platforms independently from rail, boat, cable car, and flight networks.
- A bus route should end in a loop: at a dead end MTR reverses the vehicle and the bus drives backwards with its doors on the other side.

## Why the Yutong is not the original script vehicle
Its scripts include `mtr:lib/harrys_lib.js`, which only exists for NTE (MTR 3), so it would not load, and they redraw the sign texture
14 times a second per bus. `build.py` describes the same model with native MTR parts instead: one baked mesh per material and
render stage, cached sign text, native culling. Lost: turning wheels, steering, body roll. Changed: the doors slide instead of folding.

Coordinates: OBJ (x, y, z) → car (x, -y, -z), front = -Z of the car, 16 units per block. `yutong_space()` holds floors, doorways and signs.
Doorways are 0.5 m deep on purpose: boarding is a point-in-box test per frame.

## Tested 2026-12-28 (isolated client, final jar)
Yutong: both directions, doors, lights, front/back/side signs, interior, boarding through the front door and riding four stops with
announcements. Granbird gen 3 IRB: exterior, interior, stop. Not tried: the other five Granbird liveries one by one, shaders, VulkanMod.
No before/after frame rate was measured; the original script version cannot run here to compare with.
