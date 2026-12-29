# SpritePagePacker

**Local sprite atlas packer for 2D game developers.** Pack regular PNG sprites into a single compact RGBA atlas with exact decoded pixels, transparent spacing, extruded edges, frame metadata, a report and a visual inspector. No account or network service is needed to run it.

![Original demo sprite atlas](examples/packed/atlas.png)

## Run

Python 3.10+ and Pillow 10–13 are required. The implementation was verified using Python 3.12 and Pillow 13.0.0. Extract the source archive, open a terminal in its root directory, then run:

```text
python -m pip install -r requirements.txt
python -m spritepagepacker inspect examples/sprites
python -m spritepagepacker pack examples/sprites -o my-atlas --max-size 256 --padding 2 --extrude 1
```

If Pillow is already installed, you can skip the installation command and work fully offline. The app does not fetch files or use external APIs at runtime. Run `python -m spritepagepacker --help` for more options. A regular `python -m pip install .` also adds the `spritepagepacker` terminal command.

## Pack your own sprites

```text
python -m spritepagepacker inspect ./sprites --json
python -m spritepagepacker pack ./sprites ./another/icon.png -o ./art-atlas --max-size 2048 --padding 2 --extrude 1
python -m spritepagepacker pack ./sprites -o ./mobile-atlas --power-of-two --max-size 1024
```

- Supply one or more PNGs or non-recursive directories. File stems become frame names; duplicate names (case-insensitive) are rejected instead of quietly overwriting a frame. Unicode names are supported.
- `--max-size`: maximum width and height in pixels (1–8192, default 2048). Default compact dimensions are selected by a bounded packing search. `--power-of-two` restricts both dimensions to powers of two within the limit. Neither mode guarantees globally optimal packing.
- `--padding`: transparent gap **outside** extrusion on all four sides of each frame (0–64, default 2).
- `--extrude`: copies the nearest edge pixel outward, including all RGBA channels and corners, to reduce filtering bleed (0–16, default 1). The exported frame coordinate excludes both padding and extrusion.
- `--output`: a **new output directory** beneath an existing parent directory. Inputs remain untouched. Existing destinations are refused. Each frame is independently cropped and pixel-compared before delivery. No silent replacement of an existing atlas.

## Output

| File | Purpose |
|---|---|
| `atlas.png` | A real RGBA PNG atlas. |
| `atlas.json` | TexturePacker-style frame dictionary, with `frame`, `sourceSize`, `spriteSourceSize`, `trimmed=false`, `rotated=false`; origin is top-left. |
| `report.json` | Actual source count, dimensions, byte sizes, sprite SHA-256, atlas size, coverage. |
| `preview.html` | Local visual inspector (open in a browser alongside atlas.png), with a checkerboard, selectable frame outlines and exact coordinates. No network resources. |

Example frame (coordinates are pixels):

```json
{
  "frame": {"x": 3, "y": 3, "w": 48, "h": 48},
  "rotated": false,
  "trimmed": false,
  "spriteSourceSize": {"x": 0, "y": 0, "w": 48, "h": 48},
  "sourceSize": {"w": 48, "h": 48}
}
```

Load `atlas.png` as one shared texture and use each rectangle from `atlas.json` to select the sprite; normalized UV coordinates are `x / atlas_width`, `y / atlas_height`, `w / atlas_width`, and `h / atlas_height`. Some engines use bottom-left origin or a different manifest schema; adapt that convention when importing. This is a general manifest, not an engine-specific Unity/Godot/Roblox importer.

## Verified demo and quality

The included source sprites are twelve original procedural icons created by `examples/make_demo.py`. The compact demo in `examples/packed/` is a **152×184** atlas, with **66.93%** sprite-content utilization and a **21,032-byte** PNG. The optional power-of-two example is in `examples/packed-pot/` (256×256, 28.56% coverage; sometimes power-of-two dimensions waste more space).

The packing search uses stable MaxRects best-short-side-fit for up to 256 sprites, and a deterministic best-fit shelf strategy for larger batches. It checks at most 160 candidate dimensions plus the largest allowed page. Coordinates remain integer, no sprite rotation, trimming or scaling occurs. The frame list order and the packed output are independent of input argument ordering. Identical output across different Pillow versions/platforms is not guaranteed because PNG encoders can vary.

A fixed-seed benchmark of mixed 8–40 pixel synthetic rectangles in the tested cloud environment produced a 368×256 page for 100 sprites at 57.37% content coverage in 0.69 s and an 896×1024 page for 1,000 sprites at 62.20% coverage in 0.016 s (packing-layout time only; excludes decoding, PNG saving, file I/O and metadata). Bounds and non-overlap were verified for both. Results depend on input distribution and hardware; this is not a guaranteed throughput claim.

## Tests

```text
python -m unittest discover -s tests -v
```

The seven tests exercise independent crop/reconstruction of exact decoded RGBA8 bytes (including RGB when alpha is zero), every extruded corner and edge, transparent padding, non-overlap and bounds, deterministic reordering, exact-fit/power-of-two, oversize, duplicate names, malformed file and symlink rejection, original file SHA-256 preservation, refusal of an existing destination, and a 300-sprite mixed pack. No desktop GUI or remote service is required. The exported `preview.html` is a visual aid, not a fully interactive native editor.

## Limitations

- PNG inputs only; no APNG, trimming, rotation, scaling, GIF/WebP import, nine-slice metadata, pivots, automatic mipmaps, multi-page atlases or engine plugins in this first version. If the selection cannot fit the requested single page, split it or increase the limit.
- Pixel fidelity refers to the decoded **RGBA8** values; HDR/16-bit channels and original PNG metadata, color profiles, compression and timestamps are not preserved. PNGs with embedded profiles may render differently in color-managed workflows. The original source file bytes are never edited.
- Outer padding and extrusion reduce texture filtering seams but cannot eliminate every artifact with high levels of mipmapping or anisotropy. Choose padding for the intended sampling settings.
- Layout is heuristic, not exhaustive. A failed fit is not a mathematical proof of impossibility. For very large batches, the tool uses the lower-cost shelf strategy. Limits: 2,048 sprites, 8,192 pixels per dimension, about 64 megapixels total decoded input. Very large PNGs may consume significant RAM.
- Validation runs before publishing files. A process killed during the brief output copy may leave a partially populated new directory; existing source/destination files are never overwritten. Remove the incomplete new folder manually or choose a new output directory.

## License

MIT. SpritePagePacker is an independent open-source project with no affiliation with commercial sprite atlas products. Original demo artwork is included under the same license. Pillow retains its own license.
