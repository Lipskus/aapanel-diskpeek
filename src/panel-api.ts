// One client per plugin instance. Keep the panel token and transport in the host adapter.
export function panelClient(plugin:string,header:string,onBootstrap:(data:any)=>void,tr:(msg:string)=>string,onMismatch:(version:unknown,reason:string)=>void){
 const win=window as any
 let disposed=false,blocked=false
 const mismatch= (version:unknown,reason='unknown'):never=>{
  if(!blocked){blocked=true;onMismatch(version,reason)}
  throw Error('DiskPeek version check failed.')
 }
 const pending=new Set<()=>void>()
 const api=async(method:string,params:any={})=>{
  // Back off in the browser only after an explicit lock refusal on a read.
  // Never replay installs, approvals, cleanup, settings or unknown outcomes.
  const read=['bootstrap','browse','details','job_status','sites','compare','docker_stats'].includes(method)
   ||method==='operations'&&['status','wiz_files','wiz_images','wiz_item'].includes(params.operation||'status')
   ||method==='diagnostics'&&params.operation==='list'
  for(let i=0;;i++){
   try{return await requestOnce(method,params)}
   catch(e){
    if(!read||e.code!=='busy'||i>=3||disposed)throw e
    await new Promise(resolve=>setTimeout(resolve,100*(2**i)))
   }
  }
 }
 const requestOnce=async(method:string,params:any)=>{
  if(blocked)mismatch(null)
  if(disposed)throw Error('Plugin closed.')
  const url='/plugin?action=a&name='+encodeURIComponent(plugin)+'&s='+method
  const headers={[header]:'1',[header+'-Version']:__DP_VERSION__,...(win.vite_public_request_token?{'x-http-token':win.vite_public_request_token}:{})}
  const ms=method==='updates'?5000:30000
  const control=new AbortController()
 
  let timer,request
  let cancel:()=>void
  const abort=()=>{
   cancel?.()
   control.abort()
   try{request?.abort?.()}catch{}
  }
  pending.add(abort)
  try{
   const deadline=new Promise((_,reject)=>{
    cancel=()=>reject(Error('Plugin closed.'))
    timer=setTimeout(()=>{
    reject(Error(tr('Request timed out. Refresh status before retrying.')))
    abort()
   },ms)})
   const send=async()=>{
    if(win.jQuery?.ajax){
     request=win.jQuery.ajax({url,headers,type:'POST',data:params,timeout:ms,global:false})
     return await request
    }
    const response=await fetch(url,{method:'POST',signal:control.signal,headers,body:new URLSearchParams(params)})
    if(!response.ok)throw Error('aaPanel HTTP '+response.status+' · '+tr(response.status===401||response.status===403?'Check your aaPanel session.':'Check the current status before trying again.'))
    return await response.json()
   }
   let r:any=await Promise.race([send(),deadline])
   if(typeof r==='string')r=JSON.parse(r)
   if(r?.data?.ok!==undefined)r=r.data
   if(r?.code==='version_mismatch')mismatch(r.backend_version,r.reason)
   if(r?.backend_version!==undefined&&r.backend_version!==__DP_VERSION__)mismatch(r.backend_version)
   if(r?.ok&&method==='bootstrap'&&r.data?.backend_version!==__DP_VERSION__)mismatch(r.data?.backend_version)
   if(r?.ok&&method==='updates'&&r.data?.current&&r.data.current!==__DP_VERSION__)mismatch(r.backend_version,'interface')
   if(blocked)mismatch(null)
   if(!r?.ok)throw Object.assign(Error(tr(r?.error||r?.msg||'Check aaPanel session.')),{code:r?.code})
   if(method==='bootstrap')onBootstrap(r.data)
   return r.data
  }catch(e){
   if(e instanceof Error&&!(e instanceof SyntaxError)&&e.name!=='AbortError')throw e
   throw Error(tr('Connection interrupted. Refresh status before retrying an action.'))
  }finally{clearTimeout(timer);pending.delete(abort)}
 }
 return {api,close(){
  disposed=true
  pending.forEach(abort=>abort())
  pending.clear()
 }}
}
