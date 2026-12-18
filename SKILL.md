---
name: okanagan-painting-style
description: Grandpa Bill's Okanagan painting styles in one skill — (1) OK-primitive thick palette-knife impasto at dusk/wildfire light, (2) Okanagan-realist smooth pastel after Summerland's Irvine Adams, (3) post-realist spare watercolour after Toni Onley. Use whenever Bill asks to turn a photo into a painting, edit a painting, brief an AI image tool, compare against Adams or Onley, or compose a photo: find focal points, ask which to use, pick a canvas ratio, and crop to the rule of thirds. Covers Giant's Head, Okanagan Lake, Summerland and the Penticton benches.
---

# Okanagan painting styles

One place, three ways to paint it.
Same geography rules for all three. Different surface and mood.

## 1. Pick the style

| Ask sounds like | Style | Read | Main script |
|---|---|---|---|
| "OK-primitive", impasto, palette knife, thick, glossy, folk | **1. OK-primitive** | `references/primitive-impasto.md` | `scripts/impasto.py`, `scripts/scene_tools.py` |
| "like Irvine Adams", realist, pastel, smooth, faithful | **2. Okanagan-realist** | `references/realist-adams.md` + `references/realist-adams-lessons.md` | `scripts/realist_tools.py`, `scripts/example_summerland_wildfire.py` |
| "like Toni Onley", post-realist, watercolour, spare, minimal, misty | **3. Post-realist** | `references/post-realist-onley.md` | `scripts/watercolour.py` |

If Bill doesn't name a style, ask which one. Offer a one-line description of each.
Read the chosen style's reference file before starting.

**How they relate**
- OK-primitive: more paint than the photo. Drama, texture, dusk colour.
- Realist: exactly the photo, made beautiful. One warm light, smooth blend.
- Post-realist: less than the photo. A few washes, white paper, a couple of marks.
- Good chain for the post-realist: realist pass first (fixes geography), then watercolour.

## 2. Compose first (all styles)

Before painting, run the photo through `scripts/compose.py`. Stop and ask at each ★.

1. **Find focal points.** `python3 scripts/compose.py find photo.jpg --out work/`
   It finds 2–4 candidates (stand-out shapes and bright glows) and saves
   `work/focal_candidates.jpg` with numbered circles.
   ★ Show that preview. Ask which number to build the painting around.
   Bill can also point to something else; then use `--xy x,y` in full-size pixels.
   Known landmarks (Giant's Head) beat any score: if it's in the photo and not circled, offer it.
2. **Rank canvas ratios.** `python3 scripts/compose.py ratios photo.jpg --point N --out work/`
   It tests 1:1, 4:5, 3:4, 2:3, 1.6:1, golden 10:6.161 and 2:1 (landscape and portrait),
   and saves the top two side by side with a thirds grid (`work/ratio_options.jpg`).
   ★ Show it, list the top 3–5 with canvas sizes, and ask which ratio.
3. **Crop.** `python3 scripts/compose.py crop photo.jpg --point N --ratio golden --out work/`
   (add `--portrait`, or `--third 2,2` to choose which thirds point).
   It writes `work/composed.jpg` at full resolution plus a grid preview.
   If it warns that the crop keeps too little, try another ratio or thirds point.
4. **Paint** `work/composed.jpg` in the chosen style.
   Geography fixes that need the full scene (moving a tree, adding fire behind a ridge) come
   before the crop; run them on the photo, then compose.

Ratio guide: wide subjects (skyline, lake, smoke plume) suit 2:1 or golden; tall ones
(pine, fire column) suit 4:5 or 3:4 portrait; one strong subject suits 1:1.
Bill's 10:6.161 is 1.623:1, almost exactly the golden ratio.

## 3. Geography rules (all styles)

Truth to place beats drama. Bill knows the terrain and corrects it precisely.

- **Ask first:** where the viewer stands, which way they face, what's across the lake,
  and where any fire is.
- **Giant's Head** sits across the lake at lake level, same skyline height as its range,
  with no mountain directly behind it. Trace it from a real photo; never invent it.
  Outline: `assets/giants_head_outline.json` (2576×1190 photo coords).
- **Fire behind a ridge:** the ridge face stays dark. Light only in the sky behind it.
  Never light a swale beside a ridge the fire is behind.
- **Wind and smoke:** an east wind pushes smoke toward the viewer and onto the water.
  The lake goes dull; lights go hazy.
- **Benches** (the glacial high-water terrace) are level both sides of Giant's Head and
  run south to Penticton. Across the lake they're orchards and vineyards — no trees.
- **Aerial perspective:** distant ranges are lighter and bluer than the foreground.
- Say when a placement is estimated, and offer the nudge.

## 4. Working method (all styles)

- Run each edit from the clean source, not stacked on earlier edits.
- Look before sending: a half-size preview plus a 2–3× crop of the focal area.
  Check for specks, halos, seams, rectangular mask edges, and landmarks blocked by trees.
- Borrow texture from a nearby area of the same material; never invent it.
- Mask anything in front (roofs, trees) so nothing behind shows through.
- Compose with `scripts/compose.py` (section 2). Move a framing element in the scene
  rather than crop it off.

## 5. Files and house style

- Name versions `Scene_Style_vN.jpg`, e.g. `Summerland_Wild_Fire_Onley_style_v1.jpg`.
- Paintings and photos: JPEG, quality 95. Drawings or transparency: PNG.
  Web thumbnails: 300 px wide when asked.
- Reply in short bullets, Canadian spelling, ending with **Bottom line**.
- End every reply with the 4-Way Guard line, e.g. `🟢🟢🟢🟢 ⚙️ <model>`.
- Credit line for donated photos: "AI generated from photo donated by <name> © <year> <owner>".
- When painting after a named artist, caption it "in the style of", never as their work,
  and never add their signature.

## 6. Printing (from research, Dec 2026)

- Textured "elevated" print is the best option for the impasto style:
  Arius Technology / Alta studio in Richmond, BC, or FinerWorks online (0.1–0.5 mm relief).
  Ask for brushstroke-based relief, not brightness-based.
- Printing for the realist and post-realist styles hasn't been researched yet.

## 7. Contents

```
scripts/   compose.py                           (all styles: focal points, ratio, thirds crop)
           impasto.py, scene_tools.py          (style 1)
           realist_tools.py, example_summerland_wildfire.py  (style 2)
           watercolour.py                       (style 3)
assets/    giants_head_outline.json (example images kept private)
references/ primitive-impasto.md, realist-adams.md, realist-adams-lessons.md,
            post-realist-onley.md
```
