import {readFile,stat} from 'node:fs/promises'
import {pathToFileURL} from 'node:url'
import {createFramegate} from '../site/framegate.mjs'
const api=await createFramegate(await readFile(new URL('../site/framegate.wasm',import.meta.url)))

export function run(bytes,width,height,channels=1,threshold=0,minimum=1){
  const [w,h,c,t,min]=[width,height,channels,threshold,minimum].map(Number)
  if(![w,h,c,t,min].every(Number.isSafeInteger)||w<1||h<1||![1,3,4].includes(c)||
     t<0||t>255||min<1||min>w*h)throw RangeError('Invalid dimensions or thresholds')
  const size=w*h*c
  if(!size||size>bytes.length||bytes.length%size||bytes.length/size>250000)
    throw RangeError('Expected 1 to 250000 complete packed frames')
  const session=api(w,h,{channels:c})
  const events=[]
  try{
    for(let i=0;i<bytes.length/size;i++){
      const result=session.push(bytes.subarray(i*size,(i+1)*size),t)
      if(!result||result.count<min)continue
      if(events.at(-1)?.end!==i)events.push({start:i,end:i,changes:[]})
      const current=events.at(-1)
      current.end=i+1
      current.changes.push({frame:i,count:result.count,rect:result.rect})
    }
  }finally{session.close()}
  return {frames:bytes.length/size,events}
}

if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href){
  try{
    const [source,...options]=process.argv.slice(2)
    if(!source)throw Error('Usage: node tools/motion.mjs INPUT 3 2 1 59 2')
    const info=await stat(source)
    if(!info.isFile()||info.size>64*1024*1024)throw Error('Expected a regular file within the size limit')
    const raw=await readFile(source)
    if(raw.length>64*1024*1024)throw Error('File grew beyond the size limit')
    const input=raw
    console.log(JSON.stringify(run(input,...options)))
  }catch(error){
    console.error(error.message)
    process.exitCode=1
  }
}
