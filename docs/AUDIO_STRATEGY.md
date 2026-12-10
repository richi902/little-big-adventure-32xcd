# Audio strategy

Status: **research and proposal**. Original assets must come from the user's media; Phase 1 uses generated tones and noise. No sound-fidelity or real-hardware concurrency claim is made.

The primary cartridge boot must bring up Mega-CD Mode 1 audio services while both SH-2s operate. Cartridge-resident effects/metadata may reduce drive access; compare actual packing and PCM-upload traffic before selecting them. The Sub-68k remains available for audio, resources, collision and additional gameplay, subject to measured service deadlines. No fixed CPU assignment follows from this proposal.

## Backends and conversion

Mega-CD PCM has eight sample channels and a separate 64 KiB waveform store. Its sample encoding, loop-marker handling, banked upload window and register timing differ from PS1 SPU ADPCM and DOS VOC playback. Offline decode and explicit conversion are required for those routes; storing PS1 audio bytes unchanged in PCM RAM is not playback support. The PCM manual specifies signed-magnitude waveform representation and an end/loop marker; converters must avoid producing unintended marker bytes, preserve loop metadata and handle clipping deliberately. [Sega Mega-CD PCM Sound Source Manual](https://manuals.plus/m/ff07cb62b9f5c9efe9b2e93793f0d52d1ac0a1fed1de2a6c1d2cc65f5410303d.pdf).

| Output | Proposed role | Decision required |
|---|---|---|
| Mega-CD PCM | Resident effects and buffered speech | Voice priority, sample rate, resampling quality, refill deadline and loop correctness |
| CDDA | Original music tracks where available | Track mapping, start/loop behavior and interruption policy during loads |
| 32X PWM | Alternative streamed mixer | Measure SH-2 cost, bus traffic, interrupt jitter and quality before adopting |
| YM2612/PSG via Z80/Main | Diagnostics; optional non-original fallback only with an explicit design choice | Does not preserve original sampled/orchestrated music by itself |

Preserve original music and effect content as the goal, while treating output format conversion and finite voices as engineering constraints. Do not quietly substitute an FM arrangement for original audio. Resource inventory establishes which tracks and banks exist; playback requires a later semantic mapping test.

## Buffer planning

**Illustrative estimates, not an allocation already proven:** 22,050 Hz mono at one waveform byte per sample consumes about 21.5 KiB/s; a 32 KiB speech buffer covers about 1.49 s before marker/padding overhead. Stereo doubles storage and upload demand. Compressed speech in Program RAM extends storage but needs decoding time and an uncompressed PCM destination. Select rate per asset class after listening comparisons.

Start with a fixed resident effects area and two bounded speech halves. Never overwrite an active half or switch banks while a voice's fetch can reach incomplete data. Include silence/loop sentinels, per-voice owner/generation, short-sample completion, stop-before-reuse and priority rules. Reserve headroom for mandatory narrative voice over incidental effects. Language selection should load only the active language's speech bank and localized text, subject to the original disc's actual inventory.

Sub audio service must have a known maximum interval. Break decompression, CRC, Program-RAM copies and PCM uploads into measured slices rather than blocking on one large load. SOM's inspected `src/pcm.c:32–46` paces hardware writes and `src/cd-main.c:247–251` bounds CRC work; these are source observations at `0ed60b8e9da7f745f01d8c74f37778191b5a277b`, not a reusable timing guarantee for LBA.

## Music while loading

CDDA and arbitrary data seeking compete for the same drive. Candidate policies are: finish/preload each scene's assets before music starts; prebuffer a sufficient music segment in Program RAM/PCM before a known data excursion; or convert music to a stream stored near scene data. Full uncompressed songs cannot be assumed resident. At 22,050 Hz mono, 256 KiB holds only about 11.9 seconds, consuming half of Program RAM before code and other data. A compressed stream changes the decode and quality budget and must be measured.

The choice is deliberately unresolved until Phase 1 drive/PCM concurrency measurements and Phase 2 scene dependency sizes exist. Music pause/restart at a transition may be an interim milestone behavior, not acceptance for the finished game. Budget worst-case seek and retry gaps, not just sequential read speed.

## Reproducible acceptance tests

Phase 1: boot the synthetic 32X cartridge, initialize Mega-CD Mode 1 with both SH-2s running, and generate two tones and a known ramp/loop sample; verify pitch, loop boundary, stereo routing and clipping on physical PAL and NTSC systems. Run repeated full-path resource transfers for ten minutes with a two-half PCM stream. Pass only with no measured underruns, invalid bank accesses or late service deadlines; retain an audio capture to reveal clicks invisible to counters. Then inject a delayed refill: enter defined silence and recover at a buffer boundary, without corrupting a new sample.

Later integration: compare every converted sample's duration and loop endpoints to the decoded source; listen to representative speech in German and English; test overlapping dialogue/effects, mute/pause/resume and scene music transitions. Record the selected resampler, exact conversion parameters and input/output hashes locally. No copyrighted audio fixture belongs in host tests or Git.
