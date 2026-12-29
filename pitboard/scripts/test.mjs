import {spawnSync} from 'node:child_process';
for (const script of ['assemble','test-access','test-workshop','test-recovery','test-notebook']) {
 const result=spawnSync(process.execPath,['scripts/'+script+'.mjs'],{stdio:'inherit'});
 if(result.status!==0)process.exit(result.status||1);
}
