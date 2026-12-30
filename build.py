"""Builds frankrail-bus-<version>.jar: bus vehicles for MTR 4.0.x as a resources-only, client-side Fabric mod.

Usage: python -I build.py            (sources are read from sources/*.zip, output goes to build/libs)

The Yutong ZK6108HGH was a script vehicle for NTE. Its scripts need a library that does not exist for MTR 4 and redraw a
sign texture 14 times a second for every bus, so the bus is described with MTR's own part format instead: MTR bakes the
model into one mesh per material and draws the signs with its cached text. Vertices are regrouped, not changed.
"""
import hashlib
import json
import uuid
import zipfile
from pathlib import Path

VERSION = "0.2.0"
ROOT = Path(__file__).resolve().parent
OUT = ROOT / "build/libs" / f"frankrail-bus-{VERSION}.jar"
YUTONG = "assets/mtr/yutong_zk6108/"
PX = 16
# The body reaches from z = -5.04 to z = 5.74: move its middle to the middle of the car
Z = 0.35 * PX

LIGHT, ALWAYS_ON, INTERIOR, GLASS, EXTERIOR = "LIGHT", "ALWAYS_ON_LIGHT", "INTERIOR", "INTERIOR_TRANSLUCENT", "EXTERIOR"


def part(names, position, stage=EXTERIOR, kind="NORMAL", condition="NORMAL", door=(0, 0), **more):
    return {
        "names": names, "positionDefinitions": [position], "condition": condition, "renderStage": stage, "type": kind,
        "displayXPadding": 0, "displayYPadding": 0, "displayColorCjk": "FF8A1E", "displayColor": "FF8A1E",
        "displayMaxLineHeight": 4, "displayCjkSizeRatio": 1, "displayOptions": [], "displayPadZeros": 0,
        "displayType": "DESTINATION", "displayDefaultText": "", "doorXMultiplier": door[0], "doorZMultiplier": door[1],
        "doorAnimationType": "PLUG_SLOW_2" if door != (0, 0) else "STANDARD", "renderFromOpeningDoorTime": 0,
        "renderUntilOpeningDoorTime": 0, "renderFromClosingDoorTime": 0, "renderUntilClosingDoorTime": 0,
        "flashOffTime": 0, "flashOnTime": 0, **more,
    }


def properties(parts):
    result = {"parts": parts, "modelYOffset": 0}
    for name in ("gangwayInnerSide", "gangwayInnerTop", "gangwayInnerBottom", "gangwayOuterSide", "gangwayOuterTop", "gangwayOuterBottom",
                 "barrierInnerSide", "barrierInnerTop", "barrierInnerBottom", "barrierOuterSide", "barrierOuterTop", "barrierOuterBottom"):
        result[name + "Resource"] = ""
    result.update(gangwayWidth=0, gangwayHeight=0, gangwayYOffset=0, gangwayZOffset=0, barrierWidth=0, barrierHeight=0, barrierYOffset=0, barrierZOffset=0)
    return result


def position(name, *points, flipped=False):
    points = [dict(zip("xyz", p)) for p in points]
    return {"name": name, "positions": [] if flipped else points, "positionsFlipped": points if flipped else []}


def yutong_body():
    flash = dict(flashOffTime=400, flashOnTime=400)
    front, back_front, back_rear = (-2, 17), (-2, -11), (-2, 11)
    parts = [
        part(["ext", "wheel", "fwheelR", "fwheelL"], "body"),
        part(["int__int__", "turnwheel__int__", "door_m_bb__int__", "door_m_bf__int__", "door_m_fb__int__", "door_m_ff__int__"], "body", INTERIOR),
        part(["windows__window__"], "body", GLASS),
        part(["fary__light__"], "body", LIGHT),
        part(["break__light__"], "body", LIGHT, condition="DOORS_OPENED"),
        part(["reverse__light__"], "body", LIGHT, condition="ON_ROUTE_BACKWARDS"),
        # MTR only flashes parts that move with the doors
        part(["turn_right__light__"], "body", ALWAYS_ON, condition="DOORS_OPENED", door=(0, 0.01), **flash),
    ]
    # The front door leaves slide back together; the ones of the middle door slide apart
    for leaves, door in ((("FR", "FL"), front), (("BR",), back_front), (("BL",), back_rear)):
        parts.append(part([f"door{leaf}" for leaf in leaves], "body", door=door))
        parts.append(part([f"door{leaf}int__int__" for leaf in leaves], "body", INTERIOR, door=door))
        parts.append(part([f"door{leaf}gl__window__" for leaf in leaves], "body", GLASS, door=door))
    return properties(parts), {"positionDefinitions": [position("body", (0, 0, Z))]}


def yutong_space():
    """Floors, doorways and signs: invisible boxes in the coordinates of the model"""
    floors = [
        # x1, y, z1, x2, z2
        (-1.24, .69, -.77, 1.24, 5.05), (-.38, .69, 1.82, .39, 3.97), (-1.24, 1.05, -1.6, 1.24, -.78), (-.28, 1.05, -2.93, .29, -1.39),
        (-1.24, 1.32, -4.43, 1.24, -2.94),
    ]
    # Deep enough that nobody walks through them between two frames
    doorways = [(-1.5, .69, 4.25, -1, 5.3), (-1.5, .69, -.62, -1, .65)]
    elements, outliner = [], []

    def cube(group, start, end, rotation=(0, 0, 0)):
        key = str(uuid.uuid5(uuid.NAMESPACE_URL, f"frankrail-bus/{group}/{len(elements)}"))
        elements.append({"name": group, "box_uv": True, "from": [round(v, 3) for v in start], "to": [round(v, 3) for v in end],
                         "origin": [0, 0, 0], "rotation": list(rotation), "uuid": key, "uv_offset": [0, 0], "inflate": 0, "shade": True, "mirror_uv": False})
        for o in outliner:
            if o["name"] == group:
                o["children"].append(key)
                return
        outliner.append({"name": group, "origin": [0, 0, 0], "rotation": [0, 0, 0], "uuid": str(uuid.uuid5(uuid.NAMESPACE_URL, group)), "children": [key]})

    for x1, y, z1, x2, z2 in floors:
        cube("floor", (x1 * PX, y * PX - 1, z1 * PX), (x2 * PX, y * PX, z2 * PX))
    for x1, y, z1, x2, z2 in doorways:
        cube("doorway", (x1 * PX, y * PX, z1 * PX), (x2 * PX, y * PX, z2 * PX))
    cube("sign_number", (0, 0, 0), (5, 4, 0))
    cube("sign_front", (0, 0, 0), (16, 4, 0))
    cube("sign_back", (0, 0, 0), (17, 3, 0))
    cube("sign_side", (0, 0, 0), (25, 3, 0), (0, -90, 0))
    model = {"meta": {"format_version": "5.0", "model_format": "modded_entity", "box_uv": True}, "resolution": {"width": 16, "height": 16},
             "elements": elements, "outliner": outliner, "textures": []}
    idle = dict(displayDefaultText="暂停服务|Not in Service")
    parts = [
        part(["floor"], "space", kind="FLOOR"),
        part(["doorway"], "space", kind="DOORWAY"),
        part(["sign_number"], "number", kind="DISPLAY", displayType="ROUTE_NUMBER", displayOptions=["SINGLE_LINE"]),
        part(["sign_front"], "front", kind="DISPLAY", displayOptions=["CYCLE_LANGUAGES"], displayYPadding=0.4, **idle),
        part(["sign_back"], "back", kind="DISPLAY", displayOptions=["CYCLE_LANGUAGES"], **idle),
        part(["sign_side"], "side", kind="DISPLAY", displayOptions=["CYCLE_LANGUAGES"], **idle),
    ]
    return model, properties(parts), {"positionDefinitions": [
        position("space", (0, 0, Z), flipped=True),
        position("number", (-5.6, -42.6, -5.63 * PX + Z - .3)),
        position("front", (10.9, -42.6, -5.63 * PX + Z - .3)),
        position("back", (8.6, -44.5, 4.98 * PX + Z + .3), flipped=True),
        position("side", (-1.274 * PX - .3, -25.5, -4.033 * PX + Z)),
    ]}


def yutong_vehicle():
    def model(resource, name):
        return {"modelResource": f"mtr:yutong_zk6108/{resource}", "textureResource": "", "modelPropertiesResource": f"mtr:yutong_zk6108/{name}_properties.json",
                "positionDefinitionsResource": f"mtr:yutong_zk6108/{name}_positions.json", "flipTextureV": True}

    return {
        "id": "yutong_zk6108", "name": "Yutong ZK6108HGH (city bus)", "color": "568D54", "transportMode": "BUS", "length": 11, "width": 2.6,
        "bogie1Position": round(-3.324 + .35, 3), "bogie2Position": round(1.955 + .35, 3), "couplingPadding1": 0, "couplingPadding2": 0,
        "description": "A low-floor city bus with a front and a middle door", "wikipediaArticle": "Yutong", "tags": [],
        "models": [model("yutong.obj", "body"), model("space.bbmodel", "space")], "bogie1Models": [], "bogie2Models": [],
        "hasGangway1": False, "hasGangway2": False, "hasBarrier1": False, "hasBarrier2": False, "legacyRiderOffset": 0, "bveSoundBaseResource": "yutong",
        "legacySpeedSoundBaseResource": "", "legacySpeedSoundCount": 1, "legacyUseAccelerationSoundsWhenCoasting": False, "legacyConstantPlaybackSpeed": False,
        "legacyDoorSoundBaseResource": "", "legacyDoorCloseSoundTime": 0,
    }


def dump(data):
    return (json.dumps(data, ensure_ascii=False, indent="\t") + "\n").encode("utf-8")


def main():
    files = {}
    with zipfile.ZipFile(ROOT / "sources/granbird.zip") as z:
        for name in z.namelist():
            # The .bbmodel originals are the source form of the GPL models: keep them
            if name.startswith("assets/") and not name.endswith("/"):
                files[name] = z.read(name)
    with zipfile.ZipFile(ROOT / "sources/buses4mc.zip") as z:
        for name in ("yutong.obj", "yutong.mtl", "ext.png", "int.png", "windows.png"):
            files[YUTONG + name] = z.read("assets/mtr/yutong/" + name)

    body, body_positions = yutong_body()
    model, space, space_positions = yutong_space()
    files[YUTONG + "body_properties.json"], files[YUTONG + "body_positions.json"] = dump(body), dump(body_positions)
    files[YUTONG + "space.bbmodel"], files[YUTONG + "space_properties.json"], files[YUTONG + "space_positions.json"] = dump(model), dump(space), dump(space_positions)

    resources = json.loads(files["assets/mtr/mtr_custom_resources.json"].decode("utf-8-sig"))
    for vehicle in resources["vehicles"]:
        vehicle["transportMode"] = "BUS"
    resources["vehicles"].insert(0, yutong_vehicle())
    files["assets/mtr/mtr_custom_resources.json"] = dump(resources)

    files["fabric.mod.json"] = dump({
        "schemaVersion": 1, "id": "frankrail-bus", "version": VERSION, "name": "FrankRail Bus",
        "description": "City buses and coaches for Minecraft Transit Railway.",
        "authors": ["Buses4MC (Yutong ZK6108HGH)", "Kia Granbird resource pack authors", "FrankRail"],
        "license": ["CC-BY-SA-4.0", "GPL-3.0-or-later"], "environment": "client",
        "depends": {"fabricloader": ">=0.15.0", "minecraft": "~1.20.1", "mtr": ">=4.0.5 <4.1", "fabric-resource-loader-v0": "*"},
    })
    for item in sorted((ROOT / "LICENSES").iterdir()):
        files["LICENSES/" + item.name] = item.read_bytes()
    files["LICENSES/build.py"] = Path(__file__).read_text(encoding="utf-8").encode("utf-8")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name in sorted(files):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, files[name])
    print(OUT, OUT.stat().st_size, hashlib.sha256(OUT.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
