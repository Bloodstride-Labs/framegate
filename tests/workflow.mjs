import assert from 'node:assert/strict'
import {readFile} from 'node:fs/promises'
import {run} from '../tools/motion.mjs'
const raw=await readFile(new URL('../examples/input.raw',import.meta.url))
const input=raw

const r=run(input,3,2,1,59,2)
assert.equal(r.frames,4)
assert.equal(r.events.length,1)
assert.deepEqual(r.events[0].changes[0].rect,[2,0,1,2])
assert.deepEqual([r.events[0].start,r.events[0].end],[1,3])
assert.deepEqual(run(input,3,2,1,60).events,[])
assert.throws(()=>run(input.subarray(1),3,2))
assert.throws(()=>run(input,3,2,1,256))

const separated=Uint8Array.of(0,20,30,50,70)
const separatedReport=run(separated,1,1,1,10)
assert.equal(separatedReport.frames,5)
assert.deepEqual(separatedReport.events.map(({start,end})=>[start,end]),[[1,2],[3,5]])
assert.deepEqual(separatedReport.events.map(({changes})=>changes.map(({frame})=>frame)),[[1],[3,4]])
assert.deepEqual(run(separated,1,1,1,20).events,[])

console.log('framegate workflow checks passed')
