import {locale} from './i18n'
import {ref,computed,onUnmounted} from 'vue'
export function review(api,tab,job,fail,modal,active,status){
 const sections=[['sites','Sites','Globe'],['docker','Docker','Container'],['panel','aaPanel','PanelsTopLeft'],['web','PHP and web','File'],['data','Databases and Redis','Database'],['system','System','Monitor'],['logs','Logs','ScrollText'],['backup','Backups','Archive']]
 const names={panel:'aaPanel data',web:'PHP and web servers',data:'Databases and Redis',system:'Operating system',logs:'Server logs',backup:'Backups'}
 const data=ref<any>(null),loading=ref(false),message=ref(''),filter=ref(''),risk=ref(''),service=ref(''),chosen=ref(''),monitor=ref<any>(null),idx=ref(0),confirm=ref(false),time=ref(Date.now()/1000),logIndex=ref(0)
 const clock=setInterval(()=>time.value=Date.now()/1000,1000)
 onUnmounted(()=>clearInterval(clock))
 const sample=ref<any>(null)
 const pages=[...Object.keys(names),'rules','audit']
 const rows=computed<any[]>(()=>{
  if(!data.value)return []
  const a=data.value.groups
  return a[tab.value]||[]
 })
 const filtered=computed(()=>rows.value.filter(r=>(!risk.value||status(r)===risk.value)&&(!service.value||r.service===service.value)&&[r.label,r.service,r.path,r.action].join(' ').toLowerCase().includes(filter.value.toLowerCase())))
 const current=computed(()=>filtered.value.find(r=>r.key===chosen.value)||filtered.value[idx.value*35])
 const processes=computed(()=>data.value?.processes.filter(x=>({web:/php|nginx|apache|httpd|litespeed/i,data:/redis|maria|mysql|postgres/i,system:/node|python/i}[tab.value]||/$a/).test(x.exe))||[])
 const topSize=computed(()=>rows.value.reduce((m,r)=>Math.max(m,r.size),0))
 const total=computed(()=>{const paths=new Set(rows.value.map(r=>r.path));return rows.value.reduce((s,r)=>{let path=r.path;while(path.lastIndexOf('/')>0){path=path.slice(0,path.lastIndexOf('/'));if(paths.has(path))return s}return s+r.size},0)})
 let serial=0
 async function send(operation='list',key='',days=0){
  const n=++serial,id=job.value?.id
  if(!id)return
  loading.value=true;message.value=''
  try{
   const result=await api('diagnostics',{operation,key,days,consent:operation==='sample'?'YES':'',job:id,version:data.value?.version||0})
   if(serial!==n||job.value?.id!==id)return
   if(operation==='sample'){sample.value={...result.sample,key};return}
   if(operation==='monitor'){monitor.value=result.monitor||false;return}
   data.value=result
   if(operation!=='list')confirm.value=false
  }catch(e){if(serial===n)message.value=e.message||'Could not connect to panel.'}
  finally{if(serial===n)loading.value=false}
 }
 const memory=new Map()
 let lastKey=''
 function enter(t){
  if(lastKey)memory.set(lastKey,[filter.value,risk.value,service.value,chosen.value,idx.value,logIndex.value])
  lastKey=pages.includes(t)?job.value?.id+':'+t:''

  serial++;loading.value=false;message.value='';filter.value=risk.value=service.value=chosen.value='';idx.value=logIndex.value=0;confirm.value=false;monitor.value=null;sample.value=null
  if(memory.has(lastKey)){
   const [q,r,s,k,i,l]=memory.get(lastKey)
   filter.value=q;risk.value=r;service.value=s;chosen.value=k;idx.value=i;logIndex.value=l
  }
  if(pages.includes(t)&&!active.value)send()
 }
 return {sample,sections,names,pages,data,loading,message,filter,risk,service,chosen,monitor,idx,confirm,logIndex,rows,filtered,current,processes,topSize,total,send,enter}
}
