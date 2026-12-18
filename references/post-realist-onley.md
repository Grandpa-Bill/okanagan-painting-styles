# Style 3 — Post-realist (after Toni Onley)

Keep the truth of the place, then strip away everything else.
A few transparent washes. Lots of white paper. One or two dark marks.
Adams records the Okanagan; Onley distils it.

## Who he was (for captions and gallery text)

- Toni (Norman Antonio) Onley, OC, 1928–2004. Born Douglas, Isle of Man.
- Trained in watercolour on the Isle of Man; brought the English watercolour
  tradition and a love of Japanese calligraphy to Canada in 1948.
- After his wife died in 1955, moved to **Penticton** with his two daughters.
  Taught children's and adult night classes at Penticton High School; also
  worked as a surveyor, draftsman and commercial artist.
- Turned abstract in Mexico in the late 1950s, then slowly came back to
  landscape. By about 1980 his watercolours read as landscape but stay abstract.
- Flew his own plane to paint remote coasts and the Arctic. Order of Canada, 1999.
- Best known for misty BC coastal watercolours and the subtle tones of sky.
- Facts gathered by web search, Dec 2026. Verify any new fact before publishing.

## What the style does

1. **High key.** Most of the sheet is light. Even the darkest wash lets paper glow through.
2. **Few values.** Three to five flat washes. Not a gradient in sight.
3. **Paper is a colour.** Bright sky, water glare and mist are bare paper, not white paint.
4. **Wet-in-wet and pooled edges.** Some edges bleed soft; others dry hard with a darker rim.
5. **Calligraphic marks.** A handful of quick dark strokes: a shoreline, a tree, a ridge.
   Never outline everything.
6. **Horizontal calm.** Low horizon or a single band of land between sky and water.
   Big empty sky.
7. **Muted palette.** Greys, blue-greys, ochre, sepia, a breath of warm light.
8. **Unfinished edges.** The painting fades into the paper; no hard rectangle.

## Okanagan translation

- Giant's Head becomes one flat mid-value shape on the skyline. No texture.
- Benches and orchards become a single pale ochre band.
- Okanagan Lake is mostly bare paper with one or two horizontal grey strokes.
- Smoke is a wet-in-wet grey-violet wash that bleeds into the sky.
- Pines become two or three calligraphic dark marks, not silhouettes full of needles.
- Drop the town lights. Onley rarely shows the busy human layer.

## Making it

```bash
python3 scripts/watercolour.py input.jpg output.jpg
# knobs: --bands 4 (3-6; fewer = more abstract)   --mute 0.5 (colour kept)
#        --paper 0.78 (bright areas left as paper)  --ink 0.35 (dark marks)
#        --width 1600   --seed 7 (re-roll blooms and edges)
```

- It runs in about a second. Needs `opencv-python` and `numpy`.
- Works best on a photo, or on a finished realist (Adams-style) version of the scene.
  The realist pass fixes geography first; the watercolour pass then simplifies it.
  (Example images are not in the public repo.)
- It's a base. For the closest match, brief an AI image tool (below) with the
  reference photo.

**AI image brief** (adapt the bracketed parts):
> Spare watercolour landscape on white cold-press paper, after Toni Onley. Three or four
> transparent washes in muted grey, blue-grey and pale ochre, with a breath of warm light.
> Large areas of bare white paper for sky and water. Wet-in-wet blooms in the sky, hard
> pooled edges on the land. A few quick dark calligraphic brush marks for [a pine, the
> shoreline]. [Scene: Giant's Head across Okanagan Lake from the east bench, low horizon.]
> Soft unfinished edges fading into the paper. No people, no text, no signature.

## Guardrails

- **Style only.** Paint *after* Onley. Never copy a specific Onley painting.
- **No forged signature.** Never add his name, initials or "Onley" to the image.
- **Caption honestly:** "AI generated in the style of Toni Onley" plus the photo credit.

## Common faults (check before sending)

- Muddy: too many bands or too dark. Lower `--bands`, raise `--paper`.
- Busy: ink outlines every shape. Lower `--ink` or set it to 0.
- Lost landmark: Giant's Head merged with the range. Run the realist pass first, or
  raise `--bands` by one.
- Torn-paper frame looks fake on a print: crop inside it.
