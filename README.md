# Hamlet on the NES

At **49:20**, Polonius asks what Hamlet is reading. Hamlet takes 128 frames and **33,442 polls of both controllers** to reply.

> Words, words, words.

The production stages all five acts of Shakespeare’s *Hamlet* inside *Super Mario Bros.* in about 2 hours and 41 minutes. The existing game performance player uses arbitrary code execution (ACE) to turn the two controller ports into a media stream. The voices arrive through those ports alongside the stage directions. The emulator records the resulting console audio.

![Speaking time in all five acts. Gold marks Hamlet, mint marks the rest of the cast.](evidence/timeline.svg)

## Check the numbers in under a minute

With Python 3.12, run these commands from this directory. The audit and tests use only the standard library. They work offline without a game or voice model.

```sh
python audit.py
python -m unittest discover -s tests -v
```

The audit checks the cue timeline, derives the poll range for the three-word reply, reconciles the end counters and compares the recorded digests at every capture join. It checks the consistency of the supplied measurements. Independent playback requires the external inputs below.

| Reference measurement | Result | Where to look |
| --- | ---: | --- |
| Scenes / synthesized takes / spoken words | 20 / 2,050 / 29,440 | [Cue sheet](evidence/cues.csv) |
| Stage frames / total frames | 576,557 / 581,421 | [Capture log](evidence/trace.csv) |
| Paired controller polls | 150,646,311 | [Poll cadence](evidence/latches.csv) |
| Audio DAC writes | 204,406,642 | [Checks and file hashes](evidence/checks.txt) |
| Matched joins | 23 of 23 | [Overlap digests](evidence/overlaps.json) |

### What counts as an input?

One latch samples both controller ports. The recording stores one byte per port, so **150,646,311 paired polls × 2 = 301,292,622 bytes**. A poll can repeat a previous state or hold several buttons at once. Calling this 301 million individual button presses would be misleading.

For the line above, find paragraph `407` in [cues.csv](evidence/cues.csv). It is Hamlet’s take `692` in Act II, scene 2. Its stage frame range is `[174393, 174521)`. The cumulative cadence repeats every 336 frames, covering 87,785 polls. For stage frame `f`, the poll index is `6743 + (f // 336) * 87785 + offsets[f % 336]`, with offsets from [latches.csv](evidence/latches.csv). Subtract the two indices to get `45,602,951 − 45,569,509 = 33,442`.

If you have the original recording, `python audit.py ../private/Hamlet.pads` also checks its SHA-256, length and the exact slice `[91139018:91205902]`. In 6,128 of those polls at least one port reports opposite directions simultaneously. An ordinary D-pad cannot perform that sequence by hand.

### What ran on hardware?

**The reference run was tested in RatNES under NTSC timing. Physical NES playback remains unverified.** A real-console test would need a device that supplies both ports on each latch, including multiple polls per video frame.

The original capture started at power-on and used 24 performance sections. At each join, 32 frames of pixels, audio, RAM, program counter and timing counters were compared. The host checked the DAC writes and the verifier compared the planned images against the captured stage, including held frames. The run used parallel capture, so there is no claim of a single uninterrupted hardware recording. See the [chapter list](evidence/chapters.txt) and [original verification report](evidence/checks.txt).

## Make a local production

Keep all inputs and outputs outside this checkout. The build reads local files and checks their revisions before it starts. The following layout uses sibling directories.

| Argument | Supply locally |
| --- | --- |
| `--rom` | Your own 40,976-byte World revision of *Super Mario Bros.* in iNES format. The SHA-256 is `0b3d9e1f01ed1668205bab34d6c82b0e281456e137352e4f36a9b2cfa3b66dea`. |
| `--text` | [Project Gutenberg #1524](https://www.gutenberg.org/cache/epub/1524/pg1524.txt), UTF-8 text revised September 19, 2025. Keep the header and line endings. The reference digest is in [checks.txt](evidence/checks.txt). |
| `--voice` | [Piper en_GB-vctk-medium](https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_GB/vctk/medium) with its matching `.onnx.json` beside the `.onnx` file. |
| `--engine` | A local [player checkout](https://github.com/hoodbroskillson/do-the-mario-ace) with the six matching [data files](src/data-hashes.json). Rendering also uses its `vendor` emulator sources. |
| `--out` | A new or empty directory with several GB free. Allow extra space for capture and encoding. |

In an activated Python 3.12 virtual environment, run the following from this directory.

```sh
python -m pip install -r requirements.txt
python build.py --rom ../inputs/world.nes --text ../inputs/pg1524.txt --voice ../inputs/en_GB-vctk-medium.onnx --engine ../do-the-mario-ace --out ../hamlet-build
```

The default build synthesizes the cast, times the scenes, mixes the speech, draws the stage and writes `Hamlet.pads` and `Hamlet.r08` in two bit orders. These files carry media. Keep the entire output directory private.

For video, append `--render` to that same command before starting. Use a fresh output directory for each build. The capture step also needs `rustc`, a native linker and FFmpeg on PATH. The tested host is Windows. Capture defaults to one worker. The original used `--render --workers 24`. The render step compiles a local RatNES host, checks the capture and muxes the full film with subtitles and chapters.

### Why a new build differs

The included [costumes](src/costumes.py) use four new geometric masks. Other tiles come from your local cartridge image at build time. Fresh speech synthesis can change line lengths and therefore poll counts. The measurements above describe the **original** performance.

For a repeat build, `--takes` accepts an external directory of numbered PCM takes and `--costumes` accepts a custom mask JSON file. Reusing the original private takes and masks reproduced both controller streams, the DAC data, the cue plan and the planned video byte for byte. Those inputs are omitted from this repository.

See [credits and distribution notes](NOTICE.md) for provenance. To redraw the speaking chart from the cue sheet, run `python chart.py`.
