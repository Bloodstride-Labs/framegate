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

const {createFramegate,motionEvents}=await import('../site/framegate.mjs')
const open=await createFramegate(await readFile(new URL('../site/framegate.wasm',import.meta.url)))
async function collect(chunks,width,opts){
  const events=[]
  for await(const event of motionEvents(open,chunks,width,1,opts))events.push(event)
  return events
}
for(let i=0;i<=input.length;i++){
  const stream=await collect([input.subarray(0,i),input.subarray(i)],6,{threshold:59,minimum:2})
  assert.deepEqual(stream.map(e=>[e.start,e.end]),run(input,6,1,1,59,2).events.map(e=>[e.start,e.end]))
}
const filtered=await collect([Uint8Array.of(0,9,9,1,9,9,1,1,1)],1,{startHits:2,endQuiet:2})
assert.deepEqual(filtered,[{start:3,end:7,hits:3,peak:1,peakFrame:3}])
await assert.rejects(collect([input.subarray(1)],6),/Truncated/)
const reused=new Uint8Array([1])
async function* frames(){yield reused;reused[0]=4;yield reused}
assert.equal((await collect(frames(),1))[0].peak,1)

// Keep the README example executable from a fresh checkout.
await import('../examples/first-run.mjs')

{
  const {motionClips}=await import('../site/framegate.mjs')
  const raw=Uint8Array.of(0,20,20,20,0,0,0,0,0,20)
  async function clips(split,options={}){
    const rows=[]
    for await(const clip of motionClips(open,[raw.slice(0,split),raw.slice(split)],1,1,
        {threshold:10,preRoll:1,postRoll:1,...options}))rows.push(clip)
    return rows
  }
  for(let i=0;i<=raw.length;i++)assert.deepEqual(await clips(i),[
    {start:0,end:6,events:2,hits:2,peak:1,peakFrame:1},
    {start:8,end:10,events:1,hits:1,peak:1,peakFrame:9}])
  assert.equal((await clips(3,{mergeGap:2}))[0].events,3)
  assert.deepEqual(await clips(2,{startHits:2}),[])
  await assert.rejects(clips(0,{preRoll:-1}))
  await assert.rejects(clips(0,{signal:AbortSignal.abort()}),{name:'AbortError'})

  // Padding around a hit on the last frame must stop at both recording boundaries.
  async function checkPadding(chunks,expected){
    const rows=[]
    for await(const clip of motionClips(open,chunks,1,1,
        {threshold:10,preRoll:10,postRoll:10}))rows.push(clip)
    assert.deepEqual(rows,expected)
  }
  const finalHit=Uint8Array.of(0,0,25)
  const expected=[{start:0,end:3,events:1,hits:1,peak:1,peakFrame:2}]
  for(let i=0;i<=finalHit.length;i++){
    await checkPadding([finalHit.slice(0,i),finalHit.slice(i)],expected)
  }
  await checkPadding([finalHit],expected)
  await checkPadding(Array.from(finalHit,value=>Uint8Array.of(value)),expected)
  await checkPadding([Uint8Array.of(0,0,0)],[])
}
