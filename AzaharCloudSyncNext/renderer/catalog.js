/* Public 3DS catalogue: real titles and box art, no ROM upload or API key. */
const Catalog=(()=>{
 const repo='libretro-thumbnails/Nintendo_-_Nintendo_3DS';
 const raw='https://raw.githubusercontent.com/'+repo+'/master/';
 let pending=null,source='online';
 function normalize(s){return s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();}
 function query(s){return normalize(s.replace(/\.(?:cci|3ds|cxi|cia|bcci|bcxi|bcia)$/i,'').replace(/\([^)]*\)|\[[^\]]*\]/g,' ').replace(/_/g,' ')).replace(/\bluz\b/g,'light').replace(/\bsombra\b/g,'shadow').replace(/\btrueno\b/g,'thunderflash').replace(/\bllamarada\b/g,'wildfire').replace(/\bgo 2\b/g,'go');}
 function entry(path){const file=path.split('/').pop();let title=file.replace(/\.png$/i,'').replace(/\s*\([^)]*\)/g,'').trim();title=title.replace(/^(.*), The(?= -|$)/,'The $1');return {path,title,region:/\(Europe\)/.test(file)?'EUR':/\(USA\)/.test(file)?'USA':/\(Japan\)/.test(file)?'JPN':'OTRA',cover:raw+path.split('/').map(encodeURIComponent).join('/'),key:normalize(title),filename:file};}
 async function load(){if(!pending)pending=(async()=>{try{const controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),12000);let response;try{response=await fetch('https://api.github.com/repos/'+repo+'/git/trees/master?recursive=1',{signal:controller.signal});}finally{clearTimeout(timeout);}if(!response.ok)throw Error('catalog');const data=await response.json();if(!Array.isArray(data.tree)||data.truncated)throw Error('catalog');source='online';return data.tree.filter(x=>x.path.startsWith('Named_Boxarts/')&&x.path.endsWith('.png')).map(x=>entry(x.path));}catch{source='cache';return window.CatalogPaths.map(entry);}})().catch(e=>{pending=null;throw e;});return pending;}
 async function search(text){const q=query(text);if(q.length<2)return {items:[],source};const words=q.split(' ').filter(x=>!['the','of','a','de','el','la','edition','edicion','3ds','nintendo'].includes(x));const entries=await load(),ranked=[];
 for(const item of entries){const key=item.key;let score=key===q?150:key.startsWith(q)?(words.length===1?100:120):key.includes(q)?100:0;if(!score&&words.length){const hits=words.filter(w=>key.split(' ').includes(w)).length;if(hits/words.length>=.75)score=50+hits/words.length*30;}if(score){score+=item.region==='EUR'?4:0;score+=item.filename.includes('(Rev ')?-1:0;ranked.push({...item,score});}}
 ranked.sort((a,b)=>b.score-a.score||a.title.localeCompare(b.title));const seen=new Set(),items=[];for(const item of ranked){const k=item.key+'-'+item.region;if(seen.has(k))continue;seen.add(k);items.push(item);if(items.length===8)break;}return {items,source};}
 return {search,query};
})();
