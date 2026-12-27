# Framegate 0.1.5 · Seven workflows on the six focused scenes

Each cell gives the median and p95 in milliseconds per frame pair. Lower is better.
All seven methods ran in the same process on the same inputs, with a reusable output
and scratch buffers. The reference checks cover the changed-pixel count and rectangle
at threshold 12. The scalar path and previous release are internal controls.

| Scene | Framegate 0.1.5 | Framegate 0.1.4 | Rust wide | Rust imageproc | OpenCV | NumPy | Framegate scalar |
|---|---|---|---|---|---|---|---|
| 720p grayscale · still | 0.0887 / 0.2204 | 0.0912 / 0.2046 | 0.1202 / 0.3104 | 0.3555 / 0.6427 | 0.5665 / 1.0790 | 2.5763 / 4.9590 | 0.9332 / 1.7919 |
| 720p grayscale · patch | 0.0845 / 0.1672 | 0.0848 / 0.1701 | 0.1073 / 0.2357 | 0.3611 / 0.6041 | 0.5099 / 0.9454 | 2.6674 / 4.3186 | 0.9373 / 1.5882 |
| 720p grayscale · HoneyBee | 0.0899 / 0.1866 | 0.0916 / 0.1886 | 0.1235 / 0.2486 | 0.4394 / 0.6596 | 0.5305 / 0.8706 | 2.6604 / 4.2818 | 0.9431 / 1.5183 |
| 1080p BGR · still | 0.8675 / 1.6336 | 0.8672 / 1.5682 | 0.9252 / 1.5226 | 5.4260 / 8.3731 | 5.7770 / 9.0544 | 20.9528 / 29.5493 | 5.7041 / 8.5649 |
| 1080p BGR · pan | 0.8908 / 2.0274 | 0.9495 / 2.1512 | 1.2094 / 2.6249 | 5.5013 / 10.8052 | 5.5167 / 12.2466 | 21.3760 / 42.3628 | 9.2765 / 16.1048 |
| 1080p BGR · noise | 0.9455 / 1.6544 | 0.9696 / 1.8143 | 1.1992 / 2.3771 | 5.4805 / 9.4756 | 5.7773 / 10.9777 | 21.5307 / 33.8423 | 22.7070 / 31.9129 |

## Reproduce

Use the [release benchmark setup](README.md), the same HoneyBee fixture and the previous
0.1.4 accelerated wheel. Run these commands from the repository root.

```sh
python -m bench.run --focused-scenes --samples 1200 --core 4 --cpu "Intel Core i5-13420H" --previous work/old/framegate --video work/bee.hevc --out bench/all-focused.json
python -m bench.compare_focused
python tools/site.py
```

Windows 11, Intel Core i5-13420H, logical CPU 4, one OpenCV thread. Each scene used
three warmups followed by 1,200 shuffled rounds per method. The previous release ran
adjacent to 0.1.5 with alternating order. P95 uses nearest rank. The process checked all
50,400 timed outputs. Timings include Python dispatch and exclude fixture preparation.
The machine was shared. Compare within a row and keep the older focused and paired runs
separate. Changes in load, method order and cache state can change absolute times.

[Raw nanoseconds, versions and build identifiers](all-focused.json) · [Original 30-case matrix](CASES.md)
