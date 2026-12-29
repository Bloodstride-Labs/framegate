# @bloodstride-labs/framegate

One-pass frame differencing with the same Blood kernel as the native package. Designed for browsers with WebAssembly SIMD and BigInt.

```js
import { createFramegate } from '@bloodstride-labs/framegate'
const open = await createFramegate()
const stream = open(640, 360, { channels: 4, tile: [64, 64] })
function onFrame(imageData) {
  const result = stream.push(imageData.data, 12)
  if (result) console.log(result.count, result.rect)
}
// Call stream.close() when finished.
```

Serve framegate.wasm beside framegate.mjs, or pass the module URL, WebAssembly.Module or bytes to createFramegate. For Node use readFile and pass the bytes. open(width, height, options) accepts channels (1, 3 or 4, default 4), stride in bytes, roi [x,y,width,height], tile [width,height] and scalar. The layout applies to both inputs. Use Uint8Array or Uint8ClampedArray.

compare(a,b,threshold=0) clears streaming history. push(frame,threshold=0) returns null on the first frame. reset() forgets the previous frame. Results contain count, rect, tiles, columns and rows. A pixel counts once if any non-alpha channel changes by more than the threshold. Rectangles use full-frame x,y,width,height. Empty results have all zeros. When enabled, tiles is a row-major BigUint64Array with five words per tile (count,x,y,width,height). Copy it with slice() before reuse, closing, or opening a session that may grow memory. Reuse sessions for stable dimensions and close them when done. See the [full contract](https://github.com/Bloodstride-Labs/framegate/blob/HEAD/API.md).

## Motion clip generation benchmark

795 grayscale frames · 192 × 144 · 11 matching clips. On this workload, Framegate delivered **2.93× the throughput of OpenCV Python** and 2.42× that of the previous build. It finished ahead of the reference in 90 of 90 rotating-order rounds.

| Implementation | Median per pass |
| --- | ---: |
| Framegate | 12.326 ms |
| OpenCV Python | 36.101 ms |
| Previous Framegate | 29.810 ms |

Both paths produced the same clip boundaries, hit counts and peaks. Framegate used Node.js and WebAssembly. OpenCV used Python with one thread. The timing excludes video decoding and resizing. Results are specific to these inputs on a Windows x64 laptop with an Intel Core i5-13420H. [Reproduce the benchmark and inspect all samples](https://github.com/Bloodstride-Labs/.github/tree/main/benchmarks/field/optimized).

## Build a motion highlight reel

Import motionClips alongside createFramegate. Supply the initialized factory, an iterable of raw packed byte chunks and the frame dimensions. The example keeps ten frames on either side of confirmed motion and joins clips separated by at most three frames.

~~~js
for await (const clip of motionClips(open, chunks, width, height,
  {channels: 1, threshold: 20, minimum: 50, preRoll: 10, postRoll: 10, mergeGap: 3})) {
  console.log(clip.start, clip.end, clip.peakFrame)
}
~~~

The start is inclusive and the end exclusive. Padding is clipped to the recording. The generator returns disjoint ranges with event counts, motion hits and the earliest peak frame. It holds one pending summary and reuses the Blood comparison session. Pass an AbortSignal as signal to stop between chunks. Treat results as provisional until the stream finishes because a truncated final frame is an error. This API produces an edit list and does not encode video.

## Count-only grayscale streaming

For full-frame, packed grayscale input, motionEvents and motionClips use the Blood SIMD count kernel. They skip the bounding rectangle and reuse the previous frame. Complete frames go directly to the module. Only a frame spanning chunks needs an assembly buffer. RGB, padded rows, cropped regions, tiles and scalar sessions retain the general path.

If the session exposes pushCount, it returns null on the first frame and the changed pixel count thereafter. It shares history with push and reset. The native fg_count_gray function takes two equally sized byte slices and a threshold from 0 through 255. It returns the number of absolute differences strictly above that threshold, or −1 for invalid inputs. An empty comparison returns zero.
