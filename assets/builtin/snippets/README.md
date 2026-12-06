# Captured display snippets

Optergy publishes no display schema, and only five tool types (Image, Label, Live Value,
Button, Group Box) have been seen in sample files. For every other tool (Boolean lamp,
state image, Range, Spectrum Overlay, Live Trends, override spinner ...):

1. Build one in the Display Tool on a bench head-end and Save.
2. Open the display in Display Editor and copy that tool's whole `<point type="...">...</point>` element.
3. Save it here (or in a `snippets` folder inside one of your `asset_dirs`) as `<name>.xml`, replacing the
   values that change with placeholders: `{device} {object} {instance} {x} {y} {w} {h} {layer} {read} {write} {link} {text}`,
   plus any of your own, filled from the widget's `params`.
4. Use it in a display spec: `{"type": "snippet", "snippet": "<name>", "point": "BO-1", "x": 100, "y": 200}`.

Only commit snippets you captured yourself. This folder ships empty on purpose: a guessed element name
would import as a broken display.
