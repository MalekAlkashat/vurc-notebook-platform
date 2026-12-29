import {readFileSync,writeFileSync} from 'node:fs'
const source=f=>readFileSync('source/'+f,'utf8').replaceAll('\r\n','\n')
// CC0 photo: https://commons.wikimedia.org/wiki/File:Orange_Tabby.jpg
const portrait=readFileSync('source/tabby.jpg').toString('base64')
const robot=readFileSync('source/override.png').toString('base64')
const reactions=readFileSync('source/reactions.png').toString('base64')
const image=readFileSync('source/cats.png').toString('base64')
let shell=source('shell.html').replace('</style>',source('workshop.css')+':root{--cats:url(data:image/png;base64,'+image+');--reactions:url(data:image/png;base64,'+reactions+')}</style>')
let common=source('common.js')+'\n'+source('workflow.js')
let client=source('client.js').replace(/init\(\);\s*$/,'')+'\n'+source('workspace.js')+'\n'+source('build.js')+'\n'+source('judging.js')+'\n'+source('extras.js')+'\n'+source('reactions.js')+'\n'+source('cat-layout.js')+'\n'+source('notebook-ui.js')+'\n'+source('host-navigation.js')+'\ninit();'
const assets=source('recovery.js').split('function assetList(board)')[1].split('// An upload')[0]
const ownerTools=source('notebook-shared.js')+'function assetList(board)'+assets+source('cat-changes.js')+'\n'+source('cat-editor.js')+'\n'+source('backup.js')+'\n'
new Function(common+client);new Function(common+ownerTools+client)
const html=shell+'\nconst robot="data:image/png;base64,'+robot+'";\nconst profileCat="data:image/jpeg;base64,'+portrait+'";\n'+common+client+'\n</script></body></html>\n'
writeFileSync('worker/index.js','const html='+JSON.stringify(html)+';\n'+common+'\n'+'const ownerTools='+JSON.stringify(ownerTools)+';\n'+source('cat-changes.js')+'\n'+source('private.js')+'\n'+source('recovery.js')+'\n'+source('notebook-shared.js')+'\n'+source('notebook.js')+'\n'+source('server.js')+'\n'+offlinePage.toString()+'\nexport function serverSeed(){return initial()}\nexport async function importNotebook(bucket,next){const store=r2(bucket),{board,etag}=await store.read();next.rev=board.rev+1;await notebookCommit(store,board,next,null,null,"notebook-import");ensure(await store.save(next,etag))}\n')
function offlinePage(){
 const extras=ownerTools+'\nconst management='+JSON.stringify(management).replaceAll('<','\\u003c')+';\n'+managementAttention.toString()+'\nopenOffline();';
 return html.replace('const local=false','const local=true')
  .replace('init();\n</script>',()=>extras+'\n</script>')
  .replace('<head>',`<head><meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; connect-src data:; form-action 'none'; base-uri 'none'">`)
}
if(process.argv[2]==='--offline'){
 const recovery=new Function('html','ownerTools',source('private.js')+'\nreturn ('+offlinePage.toString()+')()')(html,ownerTools)
 writeFileSync(process.argv[3],recovery)
}
