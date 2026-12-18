# Okanagan Painting Styles — a Claude skill

One place, three ways to paint it.
Turn a photo of the Okanagan Valley into a painting in one of three local styles.

| Style | Surface | After |
|---|---|---|
| **1. OK-primitive** | Thick, glossy palette-knife impasto. Dusk and wildfire light. | Grandpa Bill's own folk style |
| **2. Okanagan-realist** | Smooth blended pastel. One warm light, crisp silhouettes. | Irvine Adams (1902–1992), Summerland |
| **3. Post-realist** | Spare watercolour. A few washes, lots of white paper. | Toni Onley (1928–2004), who taught in Penticton |

## What makes it Okanagan

The skill carries hard-won geography rules:
- Giant's Head sits at lake level, with no mountain directly behind it.
- Fire behind a ridge lights the sky, never the ridge face.
- An east wind pushes smoke across the lake toward the viewer.
- The glacial benches stay level, and are orchards and vineyards, not forest.

## Composing first

`scripts/compose.py` sets up the painting before any paint goes on:
1. Finds 2–4 likely focal points and shows them numbered.
2. You pick one.
3. Ranks seven canvas ratios (1:1 to 2:1, including the golden ratio) and shows the top two.
4. Crops at full resolution with your focal point on a rule-of-thirds intersection.

## Files

| Path | What it is |
|---|---|
| `SKILL.md` | Pick a style, compose, shared rules, house style |
| `scripts/compose.py` | Find focal points, rank canvas ratios, crop to thirds |
| `references/` | One guide per style, plus lessons learned on the realist style |
| `scripts/impasto.py`, `scene_tools.py` | Style 1 tools |
| `scripts/realist_tools.py`, `example_summerland_wildfire.py` | Style 2 tools |
| `scripts/watercolour.py` | Style 3: photo → spare watercolour base |
| `assets/giants_head_outline.json` | Traced outline of Giant's Head |
| `okanagan-painting-style.skill` | The packaged skill, ready to upload |

Scripts need Python 3 with `opencv-python` and `numpy`.
Example paintings are not included; they come from a donated photo.

## Using it

**Claude:** download `okanagan-painting-style.skill` and add it as a skill.
Then ask, for example, "paint this photo like Toni Onley."

**Just the watercolour script:**
```bash
python3 scripts/watercolour.py photo.jpg painting.jpg --bands 4
```

## Respecting the artists

Paintings are made *in the style of* Irvine Adams and Toni Onley.
The skill never copies a specific work and never adds their signature.
Caption results as "AI generated in the style of …".

## Credits and licence

By Bill Broddy ("Grandpa Bill"), Summerland, BC.
[CC BY 4.0](LICENSE): reuse and adapt freely, and please credit the source.
