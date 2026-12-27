const types={json:'application/json',csv:'text/csv',md:'text/markdown',txt:'text/plain'}
export function downloadFile(name:string,format:keyof typeof types,body:string){
 const link=document.createElement('a')
 link.href=URL.createObjectURL(new Blob([body],{type:types[format]+';charset=utf-8'}))
 link.download='DiskPeek-'+name+'.'+format
 try{link.click()}finally{setTimeout(()=>URL.revokeObjectURL(link.href),3000)}
}
export function localConsent(kind:'table'|'docker'){
 const content=kind==='table'?'directory names, accounts and operation details':'image names, full IDs, dates, detected apps and container names'
 return window.confirm('This local export can include '+content+'. Keep it private. Download with identifiers?')
}
