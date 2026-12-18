# Irvine Adams — style notes and lessons learned

## Who he was (for captions and gallery text)
- Irvine Clinton Adams, 1902–1992. Born Swan Lake, Manitoba; in Summerland, BC from 1904.
- Packing house, logging, a printing course; art classes at the H. Faulkner Smith School of
  Applied and Fine Art, Vancouver (c. 1933–34). Otherwise regarded as self-taught.
- Showed in the 1933–34 *B.C. Artists* exhibitions at the Vancouver Art Gallery; later the
  Paris Salon, the Royal Society of British Artists and the Royal Institute Galleries, London.
- Painted full time from the early 1960s. Best known for pastel on rag board.
- No documented link to the Group of Seven; same subject (Canadian land), opposite language
  (they simplified and stylised; he recorded faithfully).
- Collections: Kelowna Art Gallery (*After the Rain*, its first acquisition, 1977), Penticton
  Art Gallery (*Winter Shoreline* c.1964, *The Barges Are Gone*), Summerland Museum & Archives,
  Summerland Art Gallery. Home "Sleepy Hollow" became the Adams Bird Sanctuary.
- Verify any new fact with a web search before publishing; these were gathered Dec 2026.

## What his paintings do (study set: *After the Rain*, *Winter Shoreline*)
1. One light source against cool dark. Low sun under a slate sky; warm wood in a blue snow scene.
2. A strong leading line: a wet ranch road's S-curve, a row of fence posts, piling clusters
   marching back in depth.
3. Reflections tie sky to ground: puddles in wheel ruts, meltwater pools round pilings.
4. Patient, specific detail where the eye lands: sage clumps, barbed wire, frost on twigs,
   cracked wood grain. Distance softens into blended atmosphere.
5. Surface: pastel blended smooth. No impasto, no visible strokes, faint paper tooth.
6. Palette: Okanagan dry-land golds, sage greys, slate and violet skies, aspen orange.
7. Repetition with variety: groups of similar forms, each a different size, lean and gap.

## Translating to the pipeline
| Adams trait | How the toolkit does it |
|---|---|
| Blended sky from the real photo | `clean_sky()` — paint out objects at low res, edge-preserving blend |
| Single warm source | `glow()` layers: wide soft halo, tighter core, then smoke lit from below |
| Crisp dark silhouettes | `silhouette_alpha()` from the photo; dark colour, thin warm rim on glow side |
| Drawn conifers | `fir()` — irregular tiers, skipped branches; never perfect triangles |
| Aerial perspective | ridges lighter and bluer with distance; haze band at the water |
| Detail at the focal point only | town lights and rims near the subject; plain elsewhere |
| Pastel surface | `pastel_finish()` — bilateral blend + fine tooth + vignette |

## Scene rules learned on Summerland Wild Fire (Bill's corrections)
- Giant's Head sits across the lake at lake level, same height as the range, no mountain
  directly behind it. Outline: `assets/giants_head_outline.json` (2576x1190 photo coords).
- The fire was 2–3 km behind GH on a lower ridge. Keep that ridge LOWER than GH's summit so
  only the peak is silhouetted; the glow rises behind the summit into smoke. A glow placed at
  GH's own height reads as "fire right behind it" — wrong.
- East wind: smoke drifts toward the viewer, fills the valley, sits on the water. So the
  lake is a dull smoky mirror with only a faint glow reflection; town lights are hazy.
- No fire left of the big pine; only smoke there.
- Lake Penticton glacial bench (high-water terrace ~12,000 yrs) is level both sides of GH and
  runs south to Penticton. Benches across the lake are orchards and vineyards — no trees.
- Remove the house and roof eave; Bill does not want them.
- Keep tree tops away from GH; "remove tree blocking GH" was an explicit correction.
- Drawn firs that are too regular read as "Christmas trees" — roughen them.

## Composition
- Bill's standard crops: 10:6.161 and 1.6:1. Apply the rule of thirds: focal point (GH summit
  glow) on the right-third x lower-third intersection; framing tree fills the left third.
- A wide photo cannot hold both a pine at the far left and GH on the right-third line in a
  narrower frame. Move the pine in the scene (shift its alpha) rather than lose it.
- Always check with `thirds_overlay()` before delivering, but deliver the clean image.
