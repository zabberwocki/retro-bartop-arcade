---
id: electronics-and-finishing
title: "Phase 3: Marquee, Controls & Electronics (Steps 9–11)"
sidebar_label: "3. Electronics & Finishing (Steps 9–11)"
slug: /assembly/electronics-and-finishing
---

With the structural shell cured, install the marquee hardware, monitor, controls, and compute—then close up with removable `M4` fasteners.

---

## Step 9: Speakers (`H`), LED Strip & Marquee Face (`K` or Lexan)

<div className="step-pills">
  <span className="part-pill">H (H1+H2)</span>
  <span className="part-pill">JL</span>
  <span className="part-pill">JR</span>
  <span className="part-pill">K (K1+K2) or 1/8" Lexan</span>
  <span className="tool-pill">2 × 2" Speakers</span>
  <span className="tool-pill">8 × M3×16</span>
  <span className="tool-pill">LED Strip</span>
  <span className="tool-pill">Clear Silicone / Glue</span>
</div>

![Step 9: Install Stereo 2-inch Speakers on H, LED Strip, and Marquee Face](/img/step_09_marquee_and_speakers.png)

1. **Mount Stereo Speakers**: Seat two `2"` (`50 mm`) speakers over the `Ø38 mm` grilles on **`H1`** and **`H2`** from inside the marquee box and bolt with **`8 × M3 × 16 mm`** screws/nuts (`42 × 34 mm` pattern). Feed leads down behind Screen **C**.
2. **Marquee Backlight**: Stick a `5V`/`12V` white LED strip across the inside of **`G`** or **`F`** and route its power lead down behind **C**.
3. **Marquee Graphic & Face**: Place your translucent marquee artwork against **`IB, IT, JL, JR`**, apply a thin bead of clear silicone/glue around the trim frame, and press either your cut `1/8"` (`3.175 mm`) Lexan sheet or assembled **`K` (`K1+K2`)** into the `3.4 mm` front recess.

### Mount Your Monitor Behind Screen Panel (`C`)
- Follow **[3. Monitor VESA Mount (Steps 9B–9C)](./monitor-vesa-mount)** to glue **`VM1`**, **`VM2`**, **`VM6`**, and **`VM7`** to the back of **Panel C** and bolt any `75×75` or `100×100 mm` VESA monitor flush into place with zero reprinting!
- If you haven't cut your monitor window in solid **Panel C** yet, trace your monitor's active viewing area centered horizontally on **Panel C** (matching ILTMS Step 4) and cut slowly with a fine jigsaw blade at low speed before gluing `VM1`/`VM2`, or set `SCREEN_CUTOUT_W`/`H` in [Customization](../customization) to reprint tiles `15`–`18`.

---

## Step 10: Wire Controls Externally & Bolt Control Panel (`A`)

<div className="step-pills">
  <span className="part-pill">A (A1+A2)</span>
  <span className="tool-pill">2 × Joysticks</span>
  <span className="tool-pill">14 × Buttons</span>
  <span className="tool-pill">2 × USB Encoders</span>
  <span className="tool-pill">4 × M4×20</span>
  <span className="tool-pill">2.5 mm Hex Key</span>
</div>

![Step 10: Drop Pre-Wired Control Panel A and Bolt with 4x M4x20](/img/step_10_control_panel.png)

![Control Panel A Layout Showing Page 19 Holes and M4 Mounts](/img/02_control_panel_2d.png)

1. Install **`6 × 28.6 mm`** utility buttons and **`8 × 30 mm`** action buttons from the top of **`A`**, and bolt **`2 ×` joysticks** centered under the `25.4 mm` shaft holes on the underside.
2. Wire every button and joystick microswitch into your **2 × Zero-Delay USB encoders** cleanly on your desk and bundle slack with zip ties. *(Using the project's pre-built Pi 5 image? Follow the exact [Hikig Zero Delay slot wiring diagram](https://github.com/zabberwocki/retro-bartop-arcade#2-control-panel-layout--hikig-zero-delay-wiring-diagram) in the repo README.)*
3. Feed the two USB cables into the cabinet, lower **`A`** onto the integrated `SL2` and `SR2` support ledges, and lock down with **`4 × M4 × 20 mm`** screws into the captive ledge hex nuts.

---

## Step 11: Compute, Power Cord & Bolt Back Panel (`B`)

<div className="step-pills">
  <span className="part-pill">B (B1–B4)</span>
  <span className="part-pill">E (E1–E4)</span>
  <span className="tool-pill">Pi / Mini PC</span>
  <span className="tool-pill">Power Strip</span>
  <span className="tool-pill">6 × M4×20</span>
  <span className="tool-pill">Rubber Feet (opt.)</span>
</div>

![Step 11: Route Power Cord, Seat Back Panel B, and Bolt with 6x M4x20](/img/step_11_back_panel_final.png)

1. Place a compact **3–4 outlet power strip**, your **Raspberry Pi / mini PC** (flashed with the [pre-built Raspberry Pi 5 Arcade Image](https://github.com/zabberwocki/retro-bartop-arcade/releases/latest) or your preferred OS), and the **stereo audio amplifier** securely on **Floor (`E`)** (Velcro strips or adhesive mounts work great).
2. Plug in HDMI (Pi/PC → Monitor), USB encoders, speaker amp (`3.5 mm` audio), and marquee LEDs. Power on and test all controls and sound *before* closing the back!
3. Feed the single AC cord from the power strip out through the **`26 × 24 mm` bottom-center arch** in **`B`**.
4. Seat **Back Panel (`B`)** (cooling vents at the top!) flush against the rear cleats and fasten with **`6 × M4 × 20 mm`** screws into the captive cleat nuts.
5. *(Optional)* Stick 4 non-slip rubber feet under the bottom corners of the cabinet—your bar-top arcade is ready to play!
