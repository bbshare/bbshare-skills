---
name: x-doodle-illustrator
description: Generate a cohesive set of warm-paper hand-drawn doodle illustrations for X posts, Threads, and X Articles. Use when the user asks for tweet images, X Article covers, Thread visuals, social-media infographics, or a reusable doodle-style image package from an article, news link, post draft, or key points.
---

# X Doodle Illustrator

Generate editorial doodle images that explain a post instead of merely decorating it. Keep the visual system consistent across a set, map every image to a specific content point, and save final assets in the project workspace.

## Output contract

Produce:

- `shot-config.md`, containing the image-to-content mapping and exact text for every image.
- One final raster image per planned shot, saved in the same project directory.
- A concise handoff listing each file, dimensions, intended placement, and any unresolved text or crop issue.

When the user asks for a complete X content package, let the upstream writing workflow create `post.md`; this skill focuses on the visual assets and their placement plan.

## Decide the image set

Respect an explicitly requested format. Otherwise infer it from the supplied content:

- **Single post**: create at least one image; use one 16:9 visual unless the content needs a second explanatory image.
- **Thread**: create at least two images and distribute them across different tweets. Cover the opening tension, a key mechanism or evidence point, and, when useful, the conclusion.
- **X Article**: create one 5:2 cover plus at least one 16:9 inline image. For a dense article, use two or three inline images, each tied to a different section.

Use these target sizes:

- 16:9 inline image: `1600×900` or the closest reliable generator output.
- X Article cover: `2000×800`, exactly 5:2 after post-processing.

Do not make every image a summary card. Assign distinct jobs such as conflict, mechanism, timeline, relationship, data comparison, filtering, or conclusion metaphor.

## Extract the visual brief

Before writing prompts, reduce the supplied article, post, Thread, or notes to one visual sentence per image:

> This image should help the reader understand **what**, **how**, **why it matters**, or **what changes next**.

If the input is only a URL, read the source before designing. Extract named entities, numbers, dates, mechanisms, and quoted claims. Do not invent facts, motivations, product capabilities, or statistics to make the picture more dramatic. Treat source images as factual references only.

For each image, record in `shot-config.md`:

- filename and placement
- core information
- composition and subject hierarchy
- exact text to render
- target ratio and dimensions
- what the image must not imply

Limit each image to three text layers at most: a main title, a small number of labels, and one short conclusion or value. Never put the article paragraph inside the image.

## Keep the doodle system consistent

Use this default visual language unless the user requests a different direction:

- warm off-white paper texture
- black hand-drawn marker or ink lines
- restrained blue, orange, and red accents
- editorial infographic / notebook doodle feeling
- clear visual hierarchy and generous whitespace
- mobile-readable typography and symbols
- no watermark, no fake screenshot, no photorealism, no 3D render

Use abstract interface cards, arrows, gears, gates, charts, speech bubbles, folders, or simple human figures to explain systems. Use real logos or recognizable branded UI only when the user explicitly requires them and the source supports them.

If a source image contains a third-party watermark, do not erase it. Redraw an original composition that communicates the same verified idea without copying the original layout.

## Generate each asset

Use the built-in `image_gen` tool through the image-generation skill. Do not switch to a CLI/API image workflow unless the user explicitly requests or confirms that mode.

Generate distinct shots with distinct prompts; do not batch unrelated visuals under one generic prompt. Structure each prompt around:

```text
Use case: infographic-diagram
Asset type: X Article cover / X inline image / Thread image
Primary request: <one-sentence visual explanation>
Scene/backdrop: warm off-white paper
Subject: <main objects and their relationship>
Style/medium: editorial hand-drawn doodle, black marker lines
Composition/framing: <wide layout, left-to-right flow, central metaphor, or comparison>
Color palette: black with restrained blue, orange, and red accents
Text (verbatim): "<exact short text>"
Constraints: mobile-readable, no watermark, no fake screenshot, no photorealism, no 3D
Avoid: extra text, invented numbers, copied source-image composition
```

For Chinese, English names, formulas, and numbers, mark the text as verbatim and keep it short. Ask the generator for no other text. If the model adds labels or alters a number, regenerate with a narrower prompt rather than silently accepting the error.

## Save and validate

The built-in image tool normally writes to its generated-images directory. Copy the selected final image into the current project before finishing; never leave a project-referenced image only in the default generated-images location. Use stable descriptive names such as:

```text
01-cover-2000x800.png
02-mechanism.png
03-data.png
04-filtering.png
```

Inspect every final file. Check:

1. pixel dimensions and ratio (`sips -g pixelWidth -g pixelHeight` on macOS, or an equivalent image inspection tool);
2. all Chinese text, numbers, symbols, and English proper names;
3. legibility when viewed at mobile width;
4. correspondence with the mapped paragraph or tweet;
5. visual difference between shots and consistency of the overall system.

Make non-destructive crop or resample adjustments when needed. Enforce the X Article cover at exactly 5:2; keep inline visuals at 16:9. If a generated image is compositionally wrong, regenerate it instead of stretching it aggressively.

Use relative paths in any Markdown deliverable, for example `![机制图](02-mechanism.png)`. Verify that every referenced file exists before handoff.

## Suggested shot patterns

Choose only the patterns that match the content:

- **Conflict cover**: two opposing forces, a question, or a visible before/after.
- **Mechanism map**: input → model/process → multiple outcomes.
- **Data comparison**: a few large, clearly labeled values with unequal visual weight.
- **Timeline**: no more than four to six dated milestones.
- **Relationship map**: people, organizations, products, or incentives connected by arrows.
- **Filter or gate**: ranked items pass through a rule, policy, or eligibility barrier.
- **Conclusion metaphor**: one memorable visual that expresses the article's final judgment.

## Handoff checklist

Before returning the result, confirm:

- all requested shots exist in the project directory;
- the shot plan and filenames agree;
- single-post, Thread, and X Article quantity rules are satisfied;
- the X Article cover is exactly 5:2;
- there are no unresolved placeholders, accidental watermarks, or invented claims;
- Markdown references use valid relative paths;
- the final response lists the format, image count, dimensions, and saved paths.

Do not publish or write to an X account unless the user separately and explicitly asks for that browser action.
