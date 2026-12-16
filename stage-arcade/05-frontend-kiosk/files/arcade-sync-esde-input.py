#!/usr/bin/env python3
"""
Synchronizes live SDL2 Joystick GUIDs for DragonRise (0079:0006) Zero Delay encoders
into /run/arcade/sdl_gamecontrollerconfig and ~/ES-DE/settings/es_input.xml so ES-DE
boots straight into the system carousel without prompting to configure gamepads.
"""
import os
import re
import xml.etree.ElementTree as ET

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

RUN_SDL = "/run/arcade/sdl_gamecontrollerconfig"
ES_INPUT = "/home/arcade/ES-DE/settings/es_input.xml"

# Baseline DragonRise Linux USB GUIDs (covers kernel hid-dr versions 0x0110 and 0x0111)
KNOWN_DEVICES = {
    ("03000000790000000600000010010000", "DragonRise Inc.   Generic   USB  Joystick  "),
    ("03000000790000000600000011010000", "DragonRise Inc.   Generic   USB  Joystick  "),
}

try:
    pygame.display.init()
    pygame.joystick.init()
    for idx in range(pygame.joystick.get_count()):
        js = pygame.joystick.Joystick(idx)
        js.init()
        guid = js.get_guid()
        name = js.get_name()
        if "0079" in guid or "79000000" in guid or "dragonrise" in name.lower() or "generic" in name.lower():
            KNOWN_DEVICES.add((guid, name))
    pygame.quit()
except Exception:
    pass

os.makedirs("/run/arcade", exist_ok=True)


def read_invert_flag() -> bool:
    for path in ["/run/arcade/env", "/boot/firmware/arcade.conf", "/boot/arcade.conf"]:
        if os.path.isfile(path):
            try:
                with open(path, "r", encoding="utf-8-sig", errors="ignore") as f:
                    for line in f:
                        m = re.match(r'^\s*INVERT_JOYSTICKS\s*=\s*["\']?([01trueyes]+)["\']?', line.strip(), re.I)
                        if m:
                            return m.group(1).lower() in ("1", "true", "yes")
            except Exception:
                pass
    return False


axis_suffix = "~" if read_invert_flag() else ""
sdl_lines = []
for guid, name in sorted(KNOWN_DEVICES):
    clean_name = name.replace(",", " ")
    # Map K1(0)=a(South/Accept), K2(1)=b(East/Back), K3(2)=x(West), K4(3)=y(North),
    # L1(6)=leftshoulder, R1(7)=rightshoulder, L2(4)=lefttrigger, R2(5)=righttrigger,
    # SE(8)=back(Search/Filter), ST(9)=start(Main Menu), Joystick=leftx(a0)/lefty(a1)
    sdl_lines.append(
        f"{guid},{clean_name},platform:Linux,"
        f"a:b0,b:b1,x:b2,y:b3,leftshoulder:b6,rightshoulder:b7,"
        f"lefttrigger:b4,righttrigger:b5,back:b8,start:b9,leftx:a0{axis_suffix},lefty:a1{axis_suffix},"
    )

with open(RUN_SDL, "w", encoding="utf-8") as f:
    f.write("\n".join(sdl_lines) + "\n")

# Write ~/ES-DE/settings/es_input.xml if writable
es_dir = os.path.dirname(ES_INPUT)
try:
    os.makedirs(es_dir, exist_ok=True)
    root = ET.Element("inputList")

    # Standard keyboard fallback for SSH/bench maintenance
    kb = ET.SubElement(root, "inputConfig", type="keyboard", deviceName="Keyboard", deviceGUID="-1")
    for kname, kid in [
        ("up", "1073741906"), ("down", "1073741905"), ("left", "1073741904"), ("right", "1073741903"),
        ("a", "13"), ("b", "27"), ("x", "120"), ("y", "122"),
        ("leftshoulder", "113"), ("rightshoulder", "119"),
        ("back", "8"), ("start", "32"),
    ]:
        ET.SubElement(kb, "input", name=kname, type="key", id=kid, value="1")

    for guid, name in sorted(KNOWN_DEVICES):
        cfg = ET.SubElement(root, "inputConfig", type="controller", deviceName=name, deviceGUID=guid)
        # Joystick Axes -> ES-DE D-Pad / Analog navigation (inversion controlled by INVERT_JOYSTICKS via SDL)
        ET.SubElement(cfg, "input", name="leftthumbstickup", type="axis", id="1", value="-1")
        ET.SubElement(cfg, "input", name="leftthumbstickdown", type="axis", id="1", value="1")
        ET.SubElement(cfg, "input", name="leftthumbstickleft", type="axis", id="0", value="-1")
        ET.SubElement(cfg, "input", name="leftthumbstickright", type="axis", id="0", value="1")
        ET.SubElement(cfg, "input", name="up", type="axis", id="1", value="-1")
        ET.SubElement(cfg, "input", name="down", type="axis", id="1", value="1")
        ET.SubElement(cfg, "input", name="left", type="axis", id="0", value="-1")
        ET.SubElement(cfg, "input", name="right", type="axis", id="0", value="1")
        # Buttons (SDL2 GameController virtual IDs produced by SDL_GAMECONTROLLERCONFIG above)
        for bname, bid in [
            ("a", "0"), ("b", "1"), ("x", "2"), ("y", "3"),
            ("back", "4"), ("start", "6"),
            ("leftshoulder", "9"), ("rightshoulder", "10"),
        ]:
            ET.SubElement(cfg, "input", name=bname, type="button", id=bid, value="1")
        ET.SubElement(cfg, "input", name="lefttrigger", type="axis", id="4", value="1")
        ET.SubElement(cfg, "input", name="righttrigger", type="axis", id="5", value="1")

    tree = ET.ElementTree(root)
    ET.indent(tree, space="    ")
    tree.write(ES_INPUT, encoding="utf-8", xml_declaration=True)
except Exception:
    pass
