// A transfer may last hours; only connection setup and lack of progress time out.
const fs=require('node:fs/promises'),fss=require('node:fs'),path=require('node:path');
const {Readable,Transform}=require('node:stream');const {pipeline}=require('node:stream/promises');
const {atomic,readJSON,exists,hash}=require('./files.cjs');
class TransferError extends Error{constructor(message,retry=false){super(message);this.retry=retry;}}
async function downloadFile(url,target,options={}){
 const {checksum,progress=()=>{},label='Descargando archivo',connectMs=30000,idleMs=120000,retries=2,retryDelayMs=1500}=options;
 if(!checksum||!['md5','sha256'].includes(checksum.algorithm)||!(checksum.algorithm==='md5'?/^[a-f0-9]{32}$/:/^[a-f0-9]{64}$/).test(checksum.value))throw Error('Falta una suma de verificación válida para descargar.');
 const size=options.size==null?null:Number(options.size);
 if(size!==null&&(!Number.isSafeInteger(size)||size<=0))throw Error('El tamaño de la descarga no es válido.');
 const partial=target+'.part',meta=partial+'.json',identity={url,checksum,size};
 await fs.mkdir(path.dirname(target),{recursive:true});
 if(await exists(target)&&await hash(target,checksum.algorithm)===checksum.value){progress(label+' · 100%');return target;}
 const previous=await readJSON(meta,null).catch(()=>null);
 if(JSON.stringify(previous)!==JSON.stringify(identity)){await fs.rm(partial,{force:true});await atomic(meta,identity);}
 let last;
 async function finish(){
  progress('Verificando '+path.basename(target)+'…');
  if(await hash(partial,checksum.algorithm)!==checksum.value){await fs.rm(partial,{force:true});await fs.rm(meta,{force:true});throw new TransferError('La descarga no coincide con su suma de verificación. La copia anterior se conserva.');}
  await fs.rename(partial,target);await fs.rm(meta,{force:true});progress(label+' · 100%');return target;
 }
 for(let attempt=0;attempt<=retries;attempt++){
  let offset=await exists(partial)?(await fs.stat(partial)).size:0;
  if(size!==null&&offset===size)return finish();
  if(size!==null&&offset>size){await fs.rm(partial,{force:true});offset=0;}
  const controller=new AbortController();let timer,phase='conectar';
  function arm(ms,next){clearTimeout(timer);phase=next;timer=setTimeout(()=>controller.abort(new Error('Sin progreso durante la descarga')),ms);}
  try{
   progress(`${label}${offset?' · Reanudando desde '+(offset/1024**2).toFixed(1)+' MB':''}${attempt?' · Reintento '+attempt:''}…`);
   const headers=new Headers(typeof options.headers==='function'?await options.headers():options.headers);
   headers.set('accept-encoding','identity');if(offset)headers.set('range','bytes='+offset+'-');
   arm(connectMs,'conectar');
   const response=await fetch(url,{headers,signal:controller.signal});arm(idleMs,'recibir datos');
   if(response.status===416){await fs.rm(partial,{force:true});throw new TransferError('El servidor no pudo reanudar este rango; se volverá a descargar.',true);}
   if(!response.ok)throw new TransferError(`${label}: el servidor devolvió HTTP ${response.status}.`,[408,429,500,502,503,504].includes(response.status));
   let total=size,append=false;
   if(response.status===206){
    const range=/^bytes (\d+)-(\d+)\/(\d+)$/.exec(response.headers.get('content-range')||'');
    if(!range||Number(range[1])!==offset||Number(range[2])<offset||Number(range[3])<=Number(range[2]))throw new TransferError('El servidor devolvió un rango de descarga incoherente.');
    if(size!==null&&Number(range[3])!==size)throw new TransferError('El tamaño del archivo cambió durante la descarga.');
    total=Number(range[3]);append=offset>0;
   }else{
    // Servers may ignore Range. Replace the partial file, never append a full response.
    offset=0;
    const length=response.headers.get('content-length');if(total===null&&length)total=Number(length);
   }
   if(!response.body)throw new TransferError('El servidor devolvió una descarga vacía.',true);
   let received=offset,lastUpdate=0;
   const meter=new Transform({transform(chunk,_encoding,callback){
    received+=chunk.length;arm(idleMs,'recibir datos');
    if(Date.now()-lastUpdate>250){const amount=(received/1024**2).toFixed(1)+' MB';progress(`${label} · ${total?Math.min(99,Math.floor(received/total*100))+'% · ':''}${amount}`);lastUpdate=Date.now();}
    callback(null,chunk);
   }});
   await pipeline(Readable.fromWeb(response.body),meter,fss.createWriteStream(partial,{flags:append?'a':'w',mode:0o600}));
   clearTimeout(timer);
   if(total!==null&&(await fs.stat(partial)).size!==total)throw new TransferError('La descarga quedó incompleta. Se conservará lo recibido para reanudar.',true);
   return await finish();
  }catch(error){
   const reason=controller.signal.aborted?`No hubo progreso al ${phase}.`:error.message;
   const retry=controller.signal.aborted||error.retry||['TypeError','AbortError','TimeoutError'].includes(error.name)||['ECONNRESET','EPIPE','ETIMEDOUT'].includes(error.code);
   const retained=await exists(partial);
   last=new Error(`${label}: ${reason} ${retained?'La descarga parcial se conserva para el próximo intento.':'La copia local anterior y las partidas se conservan.'}`,{cause:error});
   if(!retry||attempt===retries)throw last;
  }finally{clearTimeout(timer);controller.abort();}
  await new Promise(resolve=>setTimeout(resolve,retryDelayMs*(attempt+1)));
 }
 throw last;
}
module.exports={downloadFile};
