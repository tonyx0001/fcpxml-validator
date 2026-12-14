# Transcode comparison lab

Before relinking a proxy in an edit, compare its stream metadata with the
original. This standalone companion uses Python 3.9+ and two local ffprobe
JSON reports. It does not need access to the movies or the editing project.

## Run a comparison

In a fresh directory, use your own trusted local files and run:

```sh
ffprobe -v error -show_streams -of json original.mp4 > original.json
ffprobe -v error -show_streams -of json proxy.mp4 > proxy.json
python3 compare.py original.json proxy.json --tolerance-ms 50
```

Keep reports private. They can contain production metadata. The comparison
prints only generic labels, ratios and timing differences. Exit status 0 means
no flags, 1 means review the findings, and 2 means input or usage error.
Run the tests with `python3 -B -m unittest -v test_compare.py` in this folder.

## Three checks

1. **Color signaling.** Compare range, matrix, transfer and primaries. A
   missing field means the probe could not establish a match. Changed tags
   may be intentional. Neither result measures pixel accuracy or proves that
   a color conversion was performed correctly.
2. **Display geometry.** Multiply width by sample aspect ratio and divide by
   height. Invert for quarter turns. Flag differences above 1%. Missing SAR
   defaults to square pixels. This cannot detect a 180-degree flip or verify
   the orientation of the actual image.
3. **Timing.** Compare stream durations and the change in audio start time
   relative to video. The default threshold is 50 ms. A missing or added
   audio track is flagged. Only the first non-cover video and first audio
   are considered. No lip-sync, waveform or frame-by-frame analysis is done.

## Reproduce a controlled experiment

Use a fresh folder with a copy of compare.py and FFmpeg with libx264.
These commands create synthetic media only.

```sh
ffmpeg -f lavfi -i testsrc2=size=640x360:rate=25:duration=2 \
  -f lavfi -i sine=frequency=440:duration=2 -c:v libx264 \
  -color_range tv -colorspace bt709 -color_trc bt709 -color_primaries bt709 \
  -c:a aac source.mp4
ffmpeg -i source.mp4 -vf scale=320:180 -c:a copy -c:v libx264 scaled.mp4
ffmpeg -i source.mp4 -vf scale=320:240,setsar=1 -an -t 1 \
  -c:v libx264 -color_primaries bt470bg changed.mp4
for name in source scaled changed; do
  ffprobe -v error -show_streams -of json "$name.mp4" > "$name.json"
done
python3 compare.py source.json scaled.json
python3 compare.py source.json changed.json
```

The scaled file should retain 16:9 geometry. The changed file should flag
16:9 to 4:3, lost audio and a 1000 ms video reduction. Color results depend
on encoder and probe support. In a local run with FFmpeg 7.1 and a reduced
ffprobe 4.2.2 build, all four color fields were unavailable in both comparisons.
Use the unit tests to exercise known color-tag differences independently.
