import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { createFramegate } from '../site/framegate.mjs'

const open = await createFramegate(await readFile(new URL('../site/framegate.wasm', import.meta.url)))
const session = open(4, 2, {channels: 1, roi: [1, 0, 2, 2]})
try {
  const before = new Uint8Array(8)
  const after = Uint8Array.of(255, 0, 0, 0, 0, 0, 200, 0)
  const { count, rect } = session.compare(before, after, 30)
  assert.equal(count, 1)
  assert.deepEqual(rect, [2, 1, 1, 1])
  console.log(count + ' changed pixel at (' + rect[0] + ', ' + rect[1] + ')')
} finally {
  session.close()
}
