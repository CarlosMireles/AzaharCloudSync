const fs=require('node:fs/promises'),path=require('node:path'),{execFileSync}=require('node:child_process');
(async()=>{const pkg=require('../package.json'),os=process.platform==='darwin'?'mac':'win',arch=process.arch;
const source=os==='mac'?path.resolve('release',arch==='arm64'?'mac-arm64':'mac','Azahar Cloud Sync Next.app'):path.resolve('release/win-unpacked');
const stage=path.resolve('release/portable/AzaharCloudSyncNext');await fs.rm(path.dirname(stage),{recursive:true,force:true});await fs.mkdir(stage,{recursive:true});
if(os==='mac')execFileSync('/usr/bin/ditto',[source,path.join(stage,'Azahar Cloud Sync Next.app')]);else await fs.cp(source,stage,{recursive:true});
for(const name of ['credentials','games']){await fs.mkdir(path.join(stage,name),{recursive:true});await fs.copyFile(path.join(name,'LEEME.md'),path.join(stage,name,'LEEME.md'));}
await fs.copyFile('README.md',path.join(stage,'LEEME.md'));
const archive=path.resolve('release',`AzaharCloudSyncNext-${os}-${arch}-${pkg.version}.zip`);await fs.rm(archive,{force:true});
if(os==='mac')execFileSync('/usr/bin/ditto',['-c','-k','--sequesterRsrc','--keepParent',stage,archive]);else execFileSync('python',['-c',`import pathlib,sys,zipfile
source=pathlib.Path(sys.argv[1])
with zipfile.ZipFile(sys.argv[2],'w',zipfile.ZIP_DEFLATED) as z:
 for p in source.rglob('*'):
  if p.is_file():z.write(p,pathlib.Path(source.name)/p.relative_to(source))`,stage,archive]);
console.log(archive);})().catch(e=>{console.error(e);process.exit(1);});
