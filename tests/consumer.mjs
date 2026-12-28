import assert from 'node:assert/strict'
import {createFramegate} from '@bloodstride-labs/framegate'
import {readFile} from 'node:fs/promises'
const open=await createFramegate(await readFile(new URL(import.meta.resolve('@bloodstride-labs/framegate/framegate.wasm'))))
const session=open(1,1,{channels:1})
try{assert.equal(session.compare(Uint8Array.of(10),Uint8Array.of(40),29).count,1)}
finally{session.close()}
