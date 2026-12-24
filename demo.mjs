import { execFileSync, spawn } from 'node:child_process'
import { strict as assert } from 'node:assert'
import { createInterface } from 'node:readline'
import { tmpdir } from 'node:os'
import { join, resolve, dirname, basename } from 'node:path'
import { fileURLToPath } from 'node:url'
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, writeFileSync, rmSync } from 'node:fs'

const root = dirname(fileURLToPath(import.meta.url))
const base = join(root, 'node_modules', '@knolo')
const cli = join(base, 'cli/bin/knolo.mjs')
const mcp = join(base, 'mcp/bin/knolo-mcp.mjs')
const box = join(base, 'box/bin/knolo-box.mjs')
const mode = process.argv[2]
const scratch = mkdtempSync(join(tmpdir(), 'termshift-'))
const env = { ...process.env, HOME: scratch, USERPROFILE: scratch }
delete env.KNOLO_MCP_CONFIG
const json = p => JSON.parse(readFileSync(p, 'utf8'))
const save = (p,x) => writeFileSync(p,JSON.stringify(x,null,2)+'\n')
const run = (...args) => execFileSync(process.execPath, args, {
  cwd: scratch, env, encoding:'utf8', timeout: 180000, maxBuffer: 4*1024*1024
}).trim()

// A clean build reads only the five explicitly checked-in policy notes.
function build(dir) {
  const config = join(scratch,'box.json')
  const inputs = join(scratch,'skills')
  const empty = join(scratch,'managed')
  mkdirSync(empty)
  const files = readdirSync(join(root,'content')).filter(x=>x.endsWith('.md')).sort()
  assert.equal(files.length,5)
  for(const file of files){
    const skill = join(inputs,file.slice(0,-3))
    mkdirSync(skill,{recursive:true})
    copyFileSync(join(root,'content',file),join(skill,'SKILL.md'))
  }
  run(box,'init','--config',config,'--skills',inputs,'--managed-skills',empty,'--agent','termshift')
  run(box,'build','--config',config)
  mkdirSync(dir,{recursive:true})
  run(box,'export','--config',config,'--out',dir,'--license','Apache-2.0')
  const report = json(join(dir,'export-report.json'))
  assert.equal(report.ok,true)
  assert.deepEqual(report.images.map(im=>im.scope),['skills'])
  const {sha256,stateRoot} = report.images[0]
  // Only a relative name belongs in a shareable report.
  report.images[0].path = 'skills.v5'
  save(join(dir,'export-report.json'),report)
  save(join(dir,'pin.json'),{sha256,stateRoot})
  copyFileSync(join(scratch,'.knolo','box','policy.json'),join(dir,'policy.json'))
}

// Send JSON-RPC over a local stdio pipe. No account, client SDK or network.
async function query(config, fn) {
  const child = spawn(process.execPath,[mcp,'--config',config],{cwd:scratch,env,stdio:['pipe','pipe','inherit']})
  const rl = createInterface({input:child.stdout,crlfDelay:Infinity})
  const responses = rl[Symbol.asyncIterator]()
  const timeout = setTimeout(()=>child.kill(),180000)
  let seq=0
  async function call(method,params,notify=false){
    const id = notify ? undefined : ++seq
    child.stdin.write(JSON.stringify({jsonrpc:'2.0',id,method,params})+'\n')
    if(notify) return
    for(;;) {
      const {done,value} = await responses.next()
      if(done) throw new Error('MCP stopped before '+method)
      const result=JSON.parse(value)
      if(result.id!==id) continue
      if(result.error) throw new Error(JSON.stringify(result.error))
      if(result.result.isError) throw new Error(JSON.stringify(result.result.content))
      return result.result
    }
  }
  try {
    await call('initialize',{protocolVersion:'2025-11-25',capabilities:{},clientInfo:{name:'termshift',version:'1.0.0'}})
    await call('notifications/initialized',{},true)
    await fn(async question=>{
      const res=await call('tools/call',{name:'knolo_search',arguments:{query:question,limit:3,imageIds:['skills']}})
      return res.structuredContent ?? JSON.parse(res.content[0].text)
    })
  } finally { clearTimeout(timeout); child.stdin.end(); rl.close(); child.kill() }
}

const cases=[
  ['annual','Field Methods annual window FM FL','annual-window'],
  ['pair','Taller de Campo Laboratorio correquisitos simultáneos','corequisites'],
  ['credits','credit cap graduation 4 credits 6 credits','credit-cap']
]
async function main(){
  const seed = join(root,'evidence')
  assert.ok([undefined,'--rebuild','--generate'].includes(mode),'Unrecognized option')
  const dir = mode ? join(scratch,'build') : seed
  if (mode==='--rebuild' || mode==='--generate') build(dir)
  const pin=json(join(dir,'pin.json'))
  const image=join(dir,'skills.v5')
  const config=join(scratch,'reader.json')
  const auditDir=join(scratch,'audit')
  mkdirSync(auditDir)
  save(config, {agentId:'termshift',auditDir,mounts:[{id:'skills',path:image,...pin,
    policyPath:join(dir,'policy.json'),agents:['termshift'],principal:'box:reader'}]})
  run(cli,'verify',image)
  const tasks=[]
  await query(config,async search=>{
    for (const [tag,question,source] of cases){
      const result=await search(question)
      const hit=result.hits.find(h=>h.excerpt.includes('skills/'+source+'/SKILL.md'))
      assert.ok(hit,tag+' retrieval mismatch. Saw '+result.hits.map(x=>x.excerpt.split('\n')[0]))
      assert.equal(result.receipts[0].stateRoot,pin.stateRoot)
      console.log(tag,hit.excerpt.split('\n').slice(0,2).join(' '),hit.receiptId)
      tasks.push({tag,hit})
    }
  })
  for(const {tag,hit} of tasks){
    const exportPath=join(scratch,tag+'.receipt.json')
    run(cli,'receipt','export',hit.receiptId,'--config',config,
      '--pack-ref','julinho-22/termshift@1.0.0','--redact','--out',exportPath)
    const receipt=join(dir,tag+'.receipt.json')
    if(mode) copyFileSync(exportPath,receipt)
    const verify=run(cli,'receipt','verify',receipt,'--pack',image)
    const cite=run(cli,'receipt','cite',receipt,'--pack',image)
    const proof=JSON.parse(cite)
    assert.equal(JSON.parse(verify).ok,true)
    assert.equal(proof.version,'knolo-verified-answer-v1')
    assert.equal(proof.pack.stateRoot,pin.stateRoot)
    assert.equal(proof.pack.byteSha256,pin.sha256)
    // A citation names the bundle. The retrieved object belongs to the query record.
    const stored=json(receipt).receipt
    assert.equal(JSON.parse(verify).receiptId,stored.receiptId)
    assert.deepEqual(stored.query,json(exportPath).receipt.query)
    assert.ok(JSON.stringify(stored.queryResult).includes(hit.objectId),tag+' missing evidence')
    if(mode) {
      writeFileSync(join(dir,tag+'.verify.txt'),verify+'\n')
      writeFileSync(join(dir,tag+'.cite.json'),cite+'\n')
    } else {
      assert.deepEqual(proof,json(join(dir,tag+'.cite.json')))
      assert.equal(verify,readFileSync(join(dir,tag+'.verify.txt'),'utf8').trim())
    }
    console.log(tag,verify.slice(0,180),proof.version)
  }
  if(mode==='--generate'){
    mkdirSync(seed,{recursive:true})
    for(const name of readdirSync(dir)) copyFileSync(join(dir,name),join(seed,name))
  }
  console.log('Mount + three search/verify/cite checks passed.',pin)
}
try { await main() } finally {
  assert.equal(dirname(resolve(scratch)),resolve(tmpdir()))
  assert.ok(basename(scratch).startsWith('termshift-'))
  rmSync(scratch,{force:true,recursive:true})
}
