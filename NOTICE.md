# Credits and distribution notes

## Included material

This tree contains the theatre and capture source, replacement stage masks, timing tables, chapter markers, a chart, tests and a verification report. The chart is generated from the timing data.

The production builds on [Do the Mario ACE](https://github.com/hoodbroskillson/do-the-mario-ace) by hoodbroskillson and contributors and RatNES by Mikola Lysenko. The upstream notices are preserved in [Do-the-Mario-LICENSE.txt](Do-the-Mario-LICENSE.txt) and [RatNES-LICENSE.txt](RatNES-LICENSE.txt). Those licenses cover their respective upstream material. No blanket license has been selected for the new Hamlet work.

RatNES credits HappyLee’s [TASVideos movie 1715](https://tasvideos.org/1715M) for the opening pipe route, an unidentified contributor for the side-pipe to flag segment and MrWint’s smb-opt for the mushroom search. The remaining route is credited to RatNES.

## External inputs

- William Shakespeare wrote *Hamlet*. Dianne Bean is credited for [Project Gutenberg edition 1524](https://www.gutenberg.org/ebooks/1524). The source edition is supplied separately.
- The cast uses [Piper’s VCTK medium voice model](https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_GB/vctk/medium). The model, its configuration and synthesized takes are external.
- *Super Mario Bros.* and its characters belong to Nintendo. This is an independent fan project. The build reads tiles from a locally supplied copy of the game.
- The player data, emulator dependencies, Python packages and native tools come from their respective projects and retain their own terms.

## Keeping media separate

The source archive omits the game image, extracted graphics, original costume masks, play text, voice weights, speech recordings, music, video, save states and generated controller streams. Replays contain encoded sound and stage data even when their filenames look like simple input logs. Keep build products outside the checkout and review the actual file list before sharing any new archive.
