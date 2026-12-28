import assert from 'node:assert/strict'
import {readFile} from 'node:fs/promises'
import {execute} from '../site/workbench/operation.mjs'
import {config} from '../site/workbench/config.mjs'
const sample=Object.fromEntries(config.fields.map(f=>[f.id,f.value]))
const check=(values={})=>execute({...sample,sample:true,...values},url=>readFile(url))
const result=await check()
assert.ok(result.report!==undefined||result.file)

assert.equal(result.stats.Pixels,8400)
assert.deepEqual(result.report.rect,[90,55,130,70])
assert.equal(result.rows.reduce((a,b)=>a+b.pixels,0),8400)
assert.equal((await check({cutoff:255})).stats.Pixels,0)
await assert.rejects(check({after:{}}))

console.log('Framegate workbench checks passed')
