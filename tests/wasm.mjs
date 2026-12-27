import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { createFramegate } from '../site/framegate.mjs'

const open = await createFramegate(await readFile(new URL('../site/framegate.wasm', import.meta.url)))
for (const c of [1, 3, 4]) {
  for (const scalar of [true, false]) {
    const stride = 130*c+7
    const a = new Uint8Array(stride*3), b = a.slice()
    const run = open(130, 3, { channels: c, stride, roi: [1, 1, 129, 2], tile: [65, 1], scalar })
    for (let i = 0; i < 130*c; ++i) {
      b[stride+i] = 255
      const r = run.compare(a, b, 254)
      const changed = i >= c && i%c < 3
      assert.equal(r.count, +changed)
      assert.deepEqual(r.rect, changed ? [Math.floor(i/c), 1, 1, 1] : [0,0,0,0])
      assert.equal(Number(r.tiles[0]+r.tiles[5]), +changed)
      b[stride+i] = 0
    }
    assert.equal(run.push(a), null)
    b.fill(12)
    assert.equal(run.push(b, 12).count, 0)
    assert.equal(run.push(a, 11).count, 258)
    run.reset()
    assert.equal(run.push(b), null)
    assert.throws(() => run.push(a, -1))
    run.close()
    assert.throws(() => run.push(a))
  }
}
const empty = open(0, 0)
assert.equal(empty.compare(new Uint8Array(), new Uint8Array()).count, 0)
empty.close()
const big = open(3840, 2160, {tile: [64, 64]})
const rgba = new Uint8ClampedArray(3840*2160*4)
big.push(rgba)
rgba[rgba.length-2] = 150
assert.deepEqual(big.push(rgba).rect, [3839,2159,1,1])
big.close()
console.log('Wasm scalar, SIMD, tiles, streaming and 4K passed')
