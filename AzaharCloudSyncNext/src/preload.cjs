const {contextBridge,ipcRenderer}=require('electron');
contextBridge.exposeInMainWorld('cloud',{
 call:(action,payload)=>ipcRenderer.invoke('cloud:call',action,payload),
 onStatus:callback=>{const handler=(_event,message)=>callback(message);ipcRenderer.on('cloud:status',handler);return()=>ipcRenderer.removeListener('cloud:status',handler);}
});
