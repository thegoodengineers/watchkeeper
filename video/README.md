# How the demo video is made

Nothing in the video is staged or edited for content.

1. `video/record.py` starts a real Watchkeeper command (for example `demo bad-deploy --live`) as its own process and,
   while that run happens, captures the live dashboard (`watchkeeper.monitor`, reading the traces as they are
   written) and the operator's terminal every half second. The frames are rendered with a monospace font and
   encoded with ffmpeg. Each recording's incident id is saved, and every build writes [`video/CLIPS.md`](CLIPS.md): which committed
   trace each footage scene shows, and at what speed.
2. `video/narrate.py` turns `video/narration.txt` into speech (edge-tts).
3. `video/assemble.py` fills every number in the narration and on the title cards from the result files
   (the latest Trap Pack run's `results.json`, `bench/soak/results.json`, the recorded clips), cuts each clip to its narration and joins everything.
   Where a clip is sped up, the speed is printed on screen.

The kill-switch scene is a separate run from the main unattended run, as the brief requires one full run with no
human input.
