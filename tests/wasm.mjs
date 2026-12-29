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

const rgb = open(131, 1, {channels: 3})
const zeros = new Uint8Array(393), colors = zeros.slice()
for (const first of [0, 31, 32, 47, 48, 63, 64, 95]) {
  for (const last of [0, 31, 32, 47, 48, 63, 64, 95, 104]) {
    colors.fill(0)
    colors[first] = 128
    colors[288+last] = 129
    const r = rgb.compare(zeros, colors, 127)
    assert.equal(r.count, 2)
    assert.deepEqual(r.rect, [Math.floor(first/3), 0, 97+Math.floor(last/3)-Math.floor(first/3), 1])
  }
}
rgb.close()
console.log('Wasm sparse RGB endpoint checks passed')

for (const c of [1, 3]) {
  const a = new Uint8Array(357*c), b = a.slice()
  const run = open(357, 1, {channels: c})
  for (let i = 0; i < a.length; ++i) {
    b[i] = 129
    const r = run.compare(a, b, 128)
    assert.equal(r.count, 1)
    assert.deepEqual(r.rect, [Math.floor(i/c), 0, 1, 1])
    b[i] = 128
  }
  run.close()
}
console.log('Grouped gray and RGB cases passed')

const quiet = open(1920, 1080, {channels: 3})
const left = new Uint8Array(1920*1080*3), right = left.slice()
assert.equal(quiet.compare(left, right, 12).count, 0)
right.fill(12)
assert.equal(quiet.compare(left, right, 12).count, 0)
right[191] = 13
right[right.length-1] = 13
const edges = quiet.compare(left, right, 12)
assert.equal(edges.count, 2)
assert.deepEqual(edges.rect, [63, 0, 1857, 1080])
quiet.close()
console.log('1080p BGR quiet blocks and endpoints passed')

const dense = open(128, 13, {channels: 3, roi: [0,1,128,12], tile: [128,6]})
const u = new Uint8Array(128*13*3), v = u.slice()
v.fill(128,384,768)
v.fill(128,384*7,384*8)
v[384*3+95] = 128
v[384*3+96] = 129
v[384*9+1] = 129
const d = dense.compare(u, v, 127)
assert.equal(d.count, 259)
assert.deepEqual(d.rect,[0,1,128,9])
assert.deepEqual(Array.from(d.tiles,Number), [130,0,1,128,3,129,0,7,128,3])
dense.close()
const packed = open(128, 13, {channels: 3})
const pd = packed.compare(u, v, 127)
assert.equal(pd.count, 259)
assert.deepEqual(pd.rect, [0,1,128,9])
assert.equal(packed.compare(v, u, 128).count, 2)
packed.close()
console.log('Dense BGR row reduction and empty trailing rows passed')

for (const scalar of [true, false]) {
  const run = open(2, 1, { channels: 1, scalar })
  assert.equal(run.push(Uint8Array.of(0, 0)), null)
  assert.throws(() => run.push(Uint8Array.of(255)), RangeError)
  const r = run.push(Uint8Array.of(0, 255), 0)
  assert.equal(r.count, 1)
  assert.deepEqual(r.rect, [1, 0, 1, 1])
  run.close()
}
console.log('Rejected short frame preserves previous frame passed')

import {watchZones} from '../site/framegate.mjs'
{
  const camera=watchZones(open,4,1,[{id:'a',roi:[0,0,2,1]},{id:'b',roi:[2,0,2,1],threshold:10}])
  const frame=new Uint8Array(4)
  assert.deepEqual(camera.push(frame,0).results,[])
  frame.set([5,0,10,11])
  assert.throws(()=>camera.push(frame,0))
  const first=camera.push(frame,1)
  assert.deepEqual(first.results.map(x=>x.count),[1,1])
  frame.fill(0)
  assert.deepEqual(camera.push(frame,2).results.map(x=>x.count),[1,1])
  assert.deepEqual(first.results[1].rect,[3,0,1,1])
  camera.close()
  assert.throws(()=>camera.push(frame,3))
  assert.throws(()=>watchZones(open,4,1,[{id:'a',roi:[0,0,5,1]}]))
}

import {zoneEvents} from '../site/framegate.mjs'
{
  const frames=[[0,0,0],[1,1,0],[2,0,1],[3,0,0],[4,0,0],[10,1,1],[11,0,1],[12,1,1]]
    .map(([time,a,b])=>({time,frame:Uint8Array.of(a,b)}))
  const zones=[{id:'a',roi:[0,0,1,1]},{id:'b',roi:[1,0,1,1]}]
  const events=[]
  for await(const event of zoneEvents(open,frames,2,1,zones,{maxGap:3}))events.push(event)
  assert.deepEqual(events.map(e=>[e.id,e.start,e.lastHit,e.reason]),
    [['a',1,2,'quiet'],['b',2,3,'gap'],['a',11,12,'end']])
  let closed=0
  const counted=(...args)=>{
    const s=open(...args)
    return {push:s.push,close(){s.close();closed++}}
  }
  for await(const event of zoneEvents(counted,frames,2,1,zones))break
  assert.equal(closed,2)
}

import {zoneWindows} from '../site/framegate.mjs'
{
  const sequence=[[-1,0],[0,255],[1,0],[2,0],[15,255],[16,0]]
  const frames=sequence.map(([time,p])=>({time,frame:Uint8Array.of(p)}))
  const output=[]
  for await(const row of zoneWindows(open,frames,1,1,[{id:'x',roi:[0,0,1,1]}],
    {interval:2,maxGap:4}))output.push(row)
  assert.deepEqual(output.map(w=>[w.start,w.comparisons,w.gaps,w.zones[0].total]),
    [[-2,0,0,0],[0,2,0,2],[2,1,0,0],[14,0,1,0],[16,1,0,1]])
  assert.equal(output[1].zones[0].peakTime,0)
}

import {regions} from '../site/framegate.mjs'
{
  const session=open(7,5,{channels:1,roi:[1,1,6,4],tile:[2,2]})
  const a=new Uint8Array(35),b=a.slice()
  b[8]=b[9]=b[24]=b[27]=255
  try{
    const frame=session.compare(a,b)
    assert.deepEqual(regions(frame),[
      {rect:[1,1,2,1],count:2,blocks:1},{rect:[3,3,4,1],count:2,blocks:2}])
    assert.deepEqual(regions(frame,{connectivity:8}),[{rect:[1,1,6,3],count:4,blocks:3}])
    assert.equal(regions(frame,{minimum:2}).length,1)
    assert.throws(()=>regions(frame,{connectivity:5}))
  }finally{session.close()}
}

import {calibrateZones} from '../site/framegate.mjs'
{
  const zones=[{id:'left',roi:[0,0,2,1]},{id:'right',roi:[2,0,1,1]}]
  const frames=[[0,0,0],[1,0,1],[1,0,0],[0,0,0]].map((a,time)=>({time,frame:Uint8Array.from(a)}))
  const result=await calibrateZones(open,frames,3,1,zones,{limit:2,quantile:1})
  assert.deepEqual(result.map(r=>[r.noise,r.minimum,r.saturated]),[[1,2,false],[1,null,true]])
  await assert.rejects(calibrateZones(open,[],3,1,zones))
  const controller=new AbortController()
  controller.abort()
  await assert.rejects(calibrateZones(open,frames,3,1,zones,{signal:controller.signal}),{name:'AbortError'})
}

for(const width of [1,15,16,31,32,33,63,64,127,128,129,192,257]){
  const gray=open(width,3,{channels:1})
  const scalar=open(width,3,{channels:1,scalar:true})
  const first=Uint8Array.from({length:width*3},(_,i)=>(7*i+35)%256)
  const second=Uint8Array.from(first,(_,i)=>(31*i+19)%256)
  assert.equal(scalar.pushCount,undefined)
  for(const threshold of [0,1,20,126,127,128,254,255]){
    gray.reset()
    assert.equal(gray.pushCount(first,threshold),null)
    assert.throws(()=>gray.pushCount(first.subarray(1),threshold))
    const expected=scalar.compare(first,second,threshold).count
    assert.equal(gray.pushCount(second,threshold),expected)
    assert.equal(gray.push(first,threshold).count,expected)
    assert.equal(gray.pushCount(first,threshold),0)
  }
  gray.close()
  assert.throws(()=>gray.pushCount(first))
  scalar.close()
}
console.log('Count-only grayscale matches scalar counters across vector boundaries')
