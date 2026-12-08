const fs=require('node:fs/promises'),path=require('node:path'),os=require('node:os'),crypto=require('node:crypto');
const {atomic,readJSON,exists,id,hash,titleId,collect,snapshot,restore,heads,findSave}=require('./files.cjs');
const {Google,credentials}=require('./google.cjs');const emulator=require('./emulator.cjs');
class Service {
 constructor(root,vault,open,progress=()=>{}){this.root=root;this.progress=progress;this.google=new Google(root,vault,open,progress);}
 async init(){await fs.mkdir(this.root,{recursive:true});this.config=await readJSON(path.join(this.root,'config.json'),{schema:1,autoUpdate:true,dark:false});this.cache=await readJSON(path.join(this.root,'library.json'),[]);if(!Array.isArray(this.cache))throw Error('Biblioteca local inválida.');}
 async save(){await atomic(path.join(this.root,'config.json'),this.config);}
 dir(game){return path.join(this.root,'games',id(game.id));}
 async current(){const games=[];for(const g of this.cache){const local=await exists(path.join(this.dir(g),'rom',g.rom.name));const history=await readJSON(path.join(this.dir(g),'history.json'),[]);games.push({...g,local,size:g.rom.size/1024**3,history,last:history.length?history[history.length-1].created:'Sin empezar',pending:await exists(path.join(this.dir(g),'pending.json')),cover:await exists(path.join(this.dir(g),'cover.png'))?'data:image/png;base64,'+(await fs.readFile(path.join(this.dir(g),'cover.png'))).toString('base64'):null});}return {games,connected:!!this.config.account&&!this.config.disconnected,email:this.config.email||'',dark:!!this.config.dark,autoUpdate:this.config.autoUpdate!==false,emulator:this.config.emulator?.version||'',dataPath:this.root,driveRoot:this.config.driveRoot||'',pending:games.filter(g=>g.pending).map(g=>g.id)};}
 async configure(file){const data=await readJSON(file);credentials(data);if(this.config.account)throw Error('Desconecta la cuenta antes de sustituir las credenciales.');await atomic(path.join(this.root,'oauth-client.json'),data);}
 async account(){const d=await this.google.json('about?fields=user(permissionId,emailAddress)');if(!d.user?.permissionId)throw Error('Google no devolvió la identidad de la cuenta.');if(this.config.account&&this.config.account!==d.user.permissionId)throw Error('Esta carpeta local pertenece a otra cuenta de Google. No se mezclarán las bibliotecas.');return d.user;}
 async connect(){
  this.progress('Iniciando sesión en Google…');
  // Stage authorization: an incorrect account or cancelled consent cannot replace
  // the existing token or bind this library to another person's Drive.
  const previous=this.google;let staged;
  const candidate=new Google(this.root,{load:async()=>null,save:async tokens=>{staged=tokens;}},previous.open,this.progress);
  await candidate.authorize();
  const about=await candidate.json('about?fields=user(permissionId,emailAddress)'),a=about.user;
  if(!a?.permissionId)throw Error('Google no devolvió la identidad de la cuenta.');
  if(this.config.account&&this.config.account!==a.permissionId)throw Error('Este perfil local pertenece a '+(this.config.email||'otra cuenta')+'. Conecta esa misma cuenta para conservar su biblioteca. No se han mezclado archivos ni sustituido la sesión anterior.');
  const root=await candidate.rootFolder(this.config);
  await previous.vault.save(staged);
  candidate.vault=previous.vault;this.google=candidate;
  this.config.account=a.permissionId;this.config.email=a.emailAddress||'';this.config.driveRoot=root;this.config.disconnected=false;
  await this.save();return this.refresh();
 }
 async disconnect(){
  await emulator.closed();
  // Inspect disk as well as the cache, which can be incomplete after a crash.
  const games=path.join(this.root,'games');
  const dirs=await fs.readdir(games,{withFileTypes:true}).catch(e=>{if(e.code==='ENOENT')return [];throw e;});
  for(const entry of dirs.filter(x=>x.isDirectory()))for(const marker of ['pending.json','session.json']){
   if(await exists(path.join(games,entry.name,marker)))throw Error('Hay una partida o sesión pendiente. Recupérala y sincronízala antes de desconectar Google.');
  }
  await this.google.vault.clear();this.google.tokens=null;
  this.config.disconnected=true;await this.save();return this.current();
 }
 async refresh(){if(!this.config.account||this.config.disconnected)return this.current();await this.account();const gf=await this.google.folder(this.config.driveRoot,'games');const games=[];for(const folder of await this.google.children(gf)){if(folder.mimeType!=='application/vnd.google-apps.folder')continue;const items=await this.google.children(folder.id),meta=items.filter(x=>x.name==='metadata.json');if(meta.length>1)throw Error('Hay metadatos duplicados.');if(!meta.length)continue;const g=await this.google.read(meta[0]);if(g.schema!==1||!/^00040000[0-9a-f]{8}$/.test(g.id)||folder.name!==g.id||!g.rom?.id||!g.versions)throw Error('El juego contiene metadatos incompletos.');id(g.rom.id);id(g.versions);g.folder=folder.id;games.push(g);if(g.coverId&&!await exists(path.join(this.dir(g),'cover.png')))await this.google.download({id:id(g.coverId)},path.join(this.dir(g),'cover.png'));await this.history(g);}
 this.cache=games;await atomic(path.join(this.root,'library.json'),games);return this.current();}
 async history(g){const records=[];const files=await this.google.children(g.versions);for(const file of files.filter(x=>/^save-[a-f0-9-]+\.json$/.test(x.name))){const r=await this.google.read(file);if(typeof r.id!=='string'||!/^[a-f0-9-]{36}$/.test(r.id)||!Array.isArray(r.parents)||r.parents.some(p=>typeof p!=='string'||!/^[a-f0-9-]{36}$/.test(p))||!r.zip?.id||!/^[a-f0-9]{64}$/.test(r.sha256))throw Error('Historial de partida inválido.');id(r.zip.id);records.push(r);}await atomic(path.join(this.dir(g),'history.json'),records);return records;}
 async add(file,entry,keep){if(!this.config.account)throw Error('Conecta Google primero.');const tid=await titleId(file);if(this.cache.some(g=>g.id===tid))throw Error('Este juego ya está en la biblioteca.');const gf=await this.google.folder(this.config.driveRoot,'games'),folder=await this.google.folder(gf,tid),items=await this.google.children(folder);if(items.some(x=>x.name==='metadata.json'))throw Error('Este juego ya está en Drive. Actualiza la biblioteca.');const romFolder=await this.google.folder(folder,'rom'),versions=await this.google.folder(await this.google.folder(folder,'saves'),'versions');const rom=await this.google.upload(romFolder,file,'game.cci');let coverId=null;const cover=path.join(this.root,'temp','cover-'+tid+'.png');if(entry.cover){const u=new URL(entry.cover);if(u.origin!=='https://raw.githubusercontent.com'||!u.pathname.startsWith('/libretro-thumbnails/Nintendo_-_Nintendo_3DS/'))throw Error('Carátula de origen no permitido.');const response=await fetch(u,{signal:AbortSignal.timeout(30000)});if(!response.ok)throw Error('No se pudo descargar la carátula.');const bytes=Buffer.from(await response.arrayBuffer());if(bytes.length>10*1024**2)throw Error('Carátula demasiado grande.');await fs.mkdir(path.dirname(cover),{recursive:true});await fs.writeFile(cover,bytes);coverId=(await this.google.upload(folder,cover,'cover.png')).id;}
 const g={schema:1,id:tid,name:String(entry.title).slice(0,200),edition:entry.region||'Edición por confirmar',region:entry.region||'',rom:{id:rom.id,name:'game.cci',sha256:await hash(file),size:(await fs.stat(file)).size},versions,coverId};await this.google.publish(folder,'metadata.json',g);if(keep){const dest=path.join(this.dir(g),'rom','game.cci');await fs.mkdir(path.dirname(dest),{recursive:true});await fs.copyFile(file,dest);}return this.refresh();}
 async getRom(g){this.progress('Comprobando el juego '+g.name+'…');const p=path.join(this.dir(g),'rom',g.rom.name);if(!await exists(p)||await hash(p)!==g.rom.sha256)await this.google.download(g.rom,p,{label:'Descargando el juego '+g.name});this.progress('Verificando la ROM de '+g.name+'…');if(await hash(p)!==g.rom.sha256||await titleId(p)!==g.id)throw Error('El juego descargado no coincide con su identificación.');return p;}
 async savePath(g){if(this.config.savePaths?.[g.id])return this.config.savePaths[g.id];return findSave(this.config.userData||await emulator.userData(),g.id);}
 async pending(g,save,parents){const filename=crypto.randomUUID()+'.zip',file=path.join(this.dir(g),'saves',filename),info=await snapshot(save,file);if(!info)return false;await atomic(path.join(this.dir(g),'pending.json'),{id:crypto.randomUUID(),file,sha256:info.sha256,parents,created:new Date().toISOString(),device:os.hostname()});return true;}
 async sync(g){await emulator.closed();const pendingFile=path.join(this.dir(g),'pending.json'),p=await readJSON(pendingFile,null);if(!p)return this.current();const before=await this.history(g);if(!before.some(x=>x.id===p.id)){const zip=await this.google.upload(g.versions,p.file,path.basename(p.file));await this.google.publish(g.versions,'save-'+p.id+'.json',{id:p.id,parents:p.parents,created:p.created,device:p.device,sha256:p.sha256,zip});}await fs.rm(pendingFile,{force:true});await this.history(g);return this.current();}
 async prepareEmulator(){
  await emulator.closed();
  if(this.config.emulator&&!await exists(this.config.emulator.path))this.config.emulator=null;
  if(!this.config.emulator){
   const detected=await emulator.detect();
   if(!detected){this.config.emulator=await emulator.install(this.root,this.progress);await this.save();return;}
   this.config.emulator={path:detected,version:'Instalado en este equipo'};await this.save();
  }
  if(this.config.autoUpdate){
   const next=await emulator.latest();
   if(next.tag_name!==this.config.emulator.version){const old=this.config.emulator;this.config.emulator=await emulator.install(this.root,this.progress,next);this.config.previousEmulator=old;await this.save();}
  }
 }
 async play(g){this.progress('Comprobando Azahar y las partidas pendientes…');await emulator.closed();const sessionFile=path.join(this.dir(g),'session.json');if(await exists(sessionFile))throw Error('Hay una sesión interrumpida. Recupera la partida desde la ficha del juego.');if(await exists(path.join(this.dir(g),'pending.json')))await this.sync(g);const records=await this.history(g),h=heads(records);if(h.length>1)throw Error('Hay varios avances. Elige cuál continuar desde Historial.');const rom=await this.getRom(g);this.progress('Preparando el emulador Azahar…');await this.prepareEmulator();const save=await this.savePath(g);if(h.length){const latest=h[0],file=path.join(this.dir(g),'saves',latest.id+'.zip');await this.google.download(latest.zip,file);if(await hash(file)!==latest.sha256)throw Error('La partida no coincide con su SHA-256.');await restore(await fs.readFile(file),save,path.join(this.dir(g),'backups'));}else if(Object.keys(await collect(save)).length)throw Error('Ya hay una partida local. Impórtala desde la ficha antes de iniciar la sincronización.');await atomic(sessionFile,{save,parents:h.map(x=>x.id)});let error;try{await emulator.play(this.config.emulator.path,rom,this.progress);}catch(e){error=e;}await emulator.closed();const has=await this.pending(g,save,h.map(x=>x.id));await fs.rm(sessionFile,{force:true});if(error)throw error;if(has){this.progress('Subiendo tu partida…');await this.sync(g);}return this.current();}
 async recover(g){await emulator.closed();if(await exists(path.join(this.dir(g),'pending.json')))await this.sync(g);const p=path.join(this.dir(g),'session.json'),s=await readJSON(p,null);if(s){const has=await this.pending(g,s.save,s.parents);await fs.rm(p,{force:true});if(has)await this.sync(g);}return this.current();}
 async importSave(g,folder){await emulator.closed();if(await exists(path.join(this.dir(g),'pending.json')))throw Error('Sincroniza primero la partida pendiente.');const records=await this.history(g);if(!await this.pending(g,folder,heads(records).map(x=>x.id)))throw Error('La carpeta no contiene archivos de partida.');return this.sync(g);}
 async restoreVersion(g,version){await emulator.closed();if(await exists(path.join(this.dir(g),'pending.json'))||await exists(path.join(this.dir(g),'session.json')))throw Error('Recupera primero la sesión pendiente.');const records=await this.history(g),r=records.find(x=>x.id===version);if(!r)throw Error('La versión no existe.');const file=path.join(this.dir(g),'saves',r.id+'.zip');await this.google.download(r.zip,file);if(await hash(file)!==r.sha256)throw Error('La partida está dañada.');const target=await this.savePath(g);await restore(await fs.readFile(file),target,path.join(this.dir(g),'backups'));await this.pending(g,target,heads(records).map(x=>x.id));return this.sync(g);}
 async release(g){await fs.rm(path.join(this.dir(g),'rom'),{recursive:true,force:true});return this.current();}
 game(gid){const g=this.cache.find(g=>g.id===gid);if(!g)throw Error('Juego no encontrado.');return g;}
}
module.exports={Service};
