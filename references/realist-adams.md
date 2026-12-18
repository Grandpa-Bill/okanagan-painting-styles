# Style 2 — Okanagan-realist (after Irvine Adams)

Turn a photo of an Okanagan scene into a painting that looks like a careful pastel by
Irvine Adams: faithful to the place, softly blended, lit by one warm source, with
detail only where the eye lands. It's the realist sibling of the impasto
OK-primitive style. Same places, opposite surface.

Read `references/realist-adams-lessons.md` before starting. It has the style traits,
Adams' biography for captions, and the scene rules Bill has already corrected once,
so don't repeat those mistakes.

## Workflow

1. **Read the photo and the request.** Note what to remove (houses, eaves, wires), what
   to move (a framing tree), what to show (a landmark in silhouette), and the target ratio.
   Ask only if a geographic fact is unclear. Bill knows the terrain and corrects it precisely.
2. **Build layers back to front** in a scene script. Copy
   `scripts/example_summerland_wildfire.py` as the template: it is fully worked and
   numbered by layer. Import helpers from `scripts/realist_tools.py`.
   - Sky: `clean_sky()` keeps the photo's real clouds, paints out removed objects, and blends.
   - Light: `glow()` halo and core behind the focal point; smoke lit from below.
   - Distant ridges: `curve()` skylines, lighter and bluer with distance, with a warm rim near the light.
   - Landmark silhouette: polygon (for Giant's Head use `assets/giants_head_outline.json`).
   - Water: dull or mirror depending on the air; reflection column under the light.
   - Shore detail: `town_lights()`, haze.
   - Foreground: trees from the photo via `silhouette_alpha()` (shift with warpAffine to
     move them), plus drawn `fir()`s where needed. Keep them irregular.
   - Finish: `pastel_finish()`.
3. **Compose.** Crop with `thirds_crop(img, ratio, focal_xy, (2,2))` so the focal point
   sits on a thirds intersection. If a framing element would be cropped off, move it in
   the scene instead. Check with `thirds_overlay()`, but deliver the clean image.
4. **Look before sending.** View a half-size preview and a full-size crop of the focal
   area. Check for rectangular edges from masks, hard seams, glow hidden behind the
   silhouette, and trees blocking the landmark.
5. **Deliver** a JPEG (photo-style) named for the scene, e.g.
   `Summerland_Wild_Fire_Adams_style_1-6.jpg`. Say in a few bullets what changed and
   which Adams traits it uses. Offer one or two concrete refinements.

## Style essentials (why they matter)
- **Smooth surface:** Adams blended pastel until strokes vanished. Visible brush texture
  instantly reads as the wrong artist.
- **One warm source:** the drama in *After the Rain* comes from a single contrast. Many
  lights flatten it.
- **Silhouettes stay dark and clean:** a thin warm rim on the side toward the light is
  enough. Don't light the face of a backlit hill.
- **Detail is earned:** sharp near the focal point, softened by air everywhere else.
- **Truth to place:** Adams painted real Okanagan locations. Geography beats drama.
  Keep fire distance, wind direction, and bench heights as Bill described them.
