# Style 1 — OK-primitive (palette-knife impasto)

Bill's house style for Okanagan scenes.
It looks like a thick oil painting done with a palette knife.
The light is dusk or wildfire light.
The geography must be true to the real place.

## 1. The style (what "right" looks like)

**Paint surface**
- Thick impasto, made with a palette knife rather than brushes.
- Strokes are chunky dabs with raised ridges.
- Ridges catch a glossy, almost metallic highlight.
- Strokes follow the form: clouds swirl, hills run diagonally, foliage clumps.
- Skies are textured too, never flat.

**Palette**
- Shadows are blue-violet; midtones are lavender.
- Light is orange → pink → magenta, brightest at the horizon.
- Smoke is grey-violet, darker underneath.
- Foreground trees are near-black green, with sparkle highlights.
- Town lights are warm amber dots.

**Composition and lighting rules**
- Dark foreground silhouettes frame the view: big pine, roofline, small firs.
- Distant ranges are hazy blue-lavender and lighter than the foreground.
- Lakes are still glass. They mirror the far shore with a crisp shoreline.
- Lakes carry only faint ripples and are slightly darker and cooler than the hills.
- Fire light comes from *behind* ridges.
- A ridge in front of a fire stays dark on its face. The light is only in the sky behind it.
- Read the layers front to back: dark ridge → dark smoke band → orange glow → smoke clouds.
- Never light a ridge face, or a swale beside it, that the fire is behind.
- Landmarks must be recognisable and to scale.
  - A landmark across the lake sits on the same skyline height as its range.
  - Trace the outline from a real photo; never invent the shape.
  - Fill it with the neighbouring mountain's own brushwork so it matches.

**Signature (optional)**
- The original photo goes bottom-left, small, in a brushed-silver frame.
- Remove it when asked.

## 2. Three ways to make it

### A. Photo → painting, locally (fast, approximate)
```bash
python3 scripts/impasto.py input.jpg output.jpg --inset
# knobs: --stroke 9 (bigger = chunkier)  --relief 0.6 (gloss/ridges)
#        --dusk 0.8 (palette strength)   --sky dusk|keep   --width 2576
```
- Needs `opencv-contrib-python` (for `cv2.xphoto`) and `numpy`.
- It runs in seconds.
- It swaps a pale or overcast sky for a dusk gradient and keeps the cloud shapes.
- It's a good base, but it won't match a hand-made AI render stroke for stroke.

### B. Brief an AI image tool (closest match)
Use this prompt, adapting the bracketed parts:
> Thick impasto oil painting, palette-knife texture with glossy raised ridges and metallic
> highlights. [Scene: view from East Bench Penticton west across Okanagan Lake toward Summerland at dusk].
> Dark silhouetted ponderosa pine on the left, [house roofline lower right]. Towering smoke clouds in
> violet and grey, sunset/wildfire glow in orange, pink and magenta along the horizon. Hazy lavender
> mountain range; still, mirror-like lake with a crisp shoreline; ring of warm town lights along the shore.
> [Landmark: Giant's Head — flat-topped bluff with a steep left-facing cliff "face", same height as the range].
> Rich, saturated, primitive-folk feel; no people, no text.

Send the reference photo with the prompt so the geography is right.

### C. Edit an existing painting
Use `scripts/scene_tools.py`. Every function takes an image and returns an image:

| Need | Function | Key tips |
|---|---|---|
| Remove an inset or object | `remove_patch(im, box, src_xy)` | Copy from the same kind of content beside it; Poisson-blended. |
| Glassy lake | `mirror_lake(im, shore, bottom, x0, x1, k=4.6)` | `k` squashes the reflection so ridge and glow fit the strip. |
| Fire behind a ridge | `fire_behind(im, cx, cy, left_cut=, occluder=, smoke_y=)` | Put `smoke_y` just above the crown; `left_cut` keeps swales unlit. |
| Landmark silhouette | `outline_from_photo(...)` then `add_landmark(im, outline, texture_box, occluder=)` | `texture_box` is the face of the neighbouring mountain. |
| Shorter tree to reveal a view | `shorten_tree(im, box, cut_y, drop, texture_box, roof=)` | Drops the top and keeps the tip shape; refills sky and hills. |

**Order of operations:**
1. Remove the inset.
2. Shorten the trees.
3. Build the lake.
4. Add the fire glow and smoke.
5. Add the landmark last, so it sits on top of the glow.

## 3. Working method (lessons learned)

- **Ask about geography first.** Ask where the viewer stands, which way they face, what's across the lake, and where the fire is.
- **Run each edit from the clean source.** Re-run the whole chain from the original rather than stacking edits on edits.
- **Crop and zoom after every step.** Check at 2–3× for specks, halos and seams.
- **Borrow texture; don't invent it.**
  - Take the high-pass detail from a nearby area of the same material.
  - Clamp it to about ±22 so stray highlights don't turn into white blobs.
  - Never borrow from an area that includes a tree.
- **Use occluders.** Roofs and trees in front get a mask. Nothing painted behind them may show through.
- **Clean leftovers.** Bright highlight specks left after moving a tree go via `cv2.inpaint` on V>170 pixels.
- **Be honest about guesses.** Say when a placement (shoreline, scale) is estimated, and offer the nudge.
- **Hand off the right files.**
  - Name each version `Name_vN.jpg`.
  - Photos and paintings are JPEG, quality 95.
  - Drawings and anything transparent are PNG.

## 4. Printing it (from research, Dec 2026)

- **Real oil from a robot** is still research only.
- **Acrylic Robotics (Montreal)** uses real acrylic, but needs recorded strokes.
- **Textured "elevated" print, the best option:**
  - Arius Technology / Alta studio in Richmond, BC prints on a custom Canon Arizona.
  - FinerWorks is an online option on Dibond, with a shallow 0.1–0.5 mm relief.
  - Ask for brushstroke-based relief, not brightness-based relief.
