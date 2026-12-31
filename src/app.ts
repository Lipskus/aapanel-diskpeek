import {panelClient} from './panel-api'
import {downloadFile} from './exports'
import {locale,direction,setLanguage,tr} from './i18n'
import {wizard} from './wizard'
import {historyTools} from './history'
import {extras} from './extra'
import {review} from './review'
import {reactive,watch,nextTick} from 'vue'
import {metadata,splitMap,trend} from './dashboard'
import {panelWindow} from './window'
import {createApp,ref,computed,onUnmounted,h} from 'vue'
import {render} from './render'
import css from './style.css'
import {House,Trash2,CodeXml,Package,FileClock,ListChecks,ClipboardCheck,Check,Square,Container,Monitor,Globe,Database,PanelsTopLeft,ScrollText,Archive,Ellipsis,Settings,History,Brush,TrendingUp,Lightbulb,FolderOpen,Files,ArrowRight,FileArchive,FileText,ChevronDown,HardDrive,Scan,Layers,ChevronRight,Folder,File,ChartPie,Search,Copy,Download,RefreshCw,Expand,Minimize2,X,CheckCircle,Server,ArrowLeft,ChartNoAxesColumn,Info,LayoutDashboard,FileSearch,Clock,ShieldCheck} from 'lucide-vue-next'
const root=Array.from(document.querySelectorAll<HTMLElement>('#diskpeek02')).reverse().find(x=>!x.shadowRoot)!
const shell=panelWindow(root)
const shadow=root.attachShadow({mode:'open'})
const style=document.createElement('style');style.textContent=css;shadow.append(style)
const el=document.createElement('div');shadow.append(el)
const icons={House,Trash2,CodeXml,Package,FileClock,ListChecks,ClipboardCheck,Check,Square,Container,Monitor,Globe,Database,PanelsTopLeft,ScrollText,Archive,Ellipsis,Settings,History,Brush,TrendingUp,Lightbulb,FolderOpen,Files,ArrowRight,FileArchive,FileText,ChevronDown,HardDrive,Scan,Layers,ChevronRight,Folder,File,ChartPie,Search,Copy,Download,RefreshCw,Expand,Minimize2,X,CheckCircle,Server,ArrowLeft,ChartNoAxesColumn,Info,LayoutDashboard,FileSearch,Clock,ShieldCheck}
function versionNotice(version:unknown,reason:string){
 const alert=document.createElement('section')
 alert.setAttribute('role','alert')
 alert.tabIndex=-1
 alert.style.cssText='padding:20px;border-left:4px solid #ca8720;background:Canvas;color:CanvasText;font:15px/1.5 system-ui;overflow-wrap:anywhere'
 const actual=typeof version==='string'&&/^[0-9.]{3,24}$/.test(version)?version:'?'
 const pl=(navigator.language||'').startsWith('pl')||String(locale.value).startsWith('pl')
 const title=document.createElement('strong')
 title.textContent='DiskPeek · UI '+__DP_VERSION__+' / Python '+actual
 const message=document.createElement('p')
 const messages:Record<string,string[]>={
  manifest:['DiskPeek info.json is missing or invalid. Check the installed files against a verified ZIP before continuing.','Brak pliku info.json lub błędna zawartość. Porównaj pliki DiskPeek ze zweryfikowaną paczką ZIP.'],
  package:['Installed DiskPeek files disagree. Restore a complete, verified package before continuing.','Pliki DiskPeek są niespójne. Przywróć kompletną, zweryfikowaną paczkę.'],
  runtime:['aaPanel is running an older copy of the Python adapter. Use Home → Restart → Restart Panel, then reopen DiskPeek. Do not reboot the server.','aaPanel używa poprzedniej kopii modułu Python. Wybierz Home → Restart → Restart Panel i otwórz DiskPeek ponownie. Nie restartuj serwera.'],
  interface:['Reload the page and reopen DiskPeek. If the warning persists, verify the installed interface.','Odśwież stronę i otwórz DiskPeek ponownie. Jeśli problem wróci, sprawdź pliki interfejsu.'],
  unknown:['Reload the page and reopen DiskPeek. If the versions still differ, check the installed package and loaded Python module.','Odśwież stronę i otwórz DiskPeek ponownie. Jeśli wersje nadal się różnią, sprawdź paczkę oraz załadowany moduł Python.']
 }
 message.textContent=(Object.prototype.hasOwnProperty.call(messages,reason)?messages[reason]:messages.unknown)[pl?1:0]
 alert.append(title,message)
 el.hidden=true
 el.inert=true
 shadow.append(alert)
 alert.focus()
}
const client=panelClient('diskpeek','X-DiskPeek',data=>setLanguage(data.language),tr,versionNotice)
const api=client.api
let disposed=false
const app=createApp({render,setup(){
 const ext=ref(''),since=ref('');const boot=ref<any>({roots:[],history:[],services:[]}),job=ref<any>(null),tab=ref('home'),scope=ref('/'),modal=ref(''),err=ref(''),loading=ref(false),busy=ref(false),list=ref<any>({rows:[]}),detail=ref<any>(null),parent=ref(1),page=ref(0),sort=ref('size'),asc=ref(false),q=ref(''),minimum=ref(''),kind=ref(''),owner=ref(''),md=ref(''),copy=ref(''),stop=ref(false),wide=ref(false)
 const bytes=(n:number)=>{if(n==null)return '—';let i=Math.min(5,Math.floor(Math.log(Math.max(1,n))/Math.log(1024)));return (n/1024**i).toLocaleString(locale.value,{maximumFractionDigits:2})+' '+['B','KiB','MiB','GiB','TiB','PiB'][i]}
 const forms={file:['file','files','files'],result:['result','results','results'],skip:['skip','skips','skips'],op:['action','actions','actions'],item:['item','items','items']}
 function plural(n,key){n=Number(n||0);if(locale.value!=='en')return num(n)+' '+tr(({file:'Files',result:'Results',skip:'Skipped',op:'Actions',item:'Items'})[key]);return num(n)+' '+forms[key][n===1?0:1]}
 const num=(n:number)=>Number(n||0).toLocaleString(locale.value)
 const date=(n:number)=>n?new Date(n*1000).toLocaleString(locale.value):'—'
 const state:any={queued:'Queued',running:'Scanning',done:'Completed',partial:'Partial result',cancelled:'Cancelled',failed:'Error'}
 const days=ref(7),extra=ref(false),branches=ref<any>({})
 const navigation=[['home','House','Overview'],['areas','ChartNoAxesColumn','Analyzer'],['plan','Trash2','Cleanup'],['history','History','History'],['settings','Settings','Settings']]
 const good=computed(()=>boot.value.history?.find(x=>x.id===boot.value.usable))
 function latest(){const b=boot.value;job.value=b.job&&!['queued','running','done'].includes(b.job.state)&&good.value?good.value:b.job}

 const series=computed(()=>trend(boot.value.measurements||[],job.value,days.value))
 const axis=computed(()=>{
   const values=series.value.map(x=>x.used),min=Math.min(...values),max=Math.max(...values)
   if(min===max)return [bytes(min)]
   const labels=[1,2/3,1/3,0].map(t=>bytes(min+t*(max-min)))
   return new Set(labels).size===4?labels:[1,2/3,1/3,0].map(t=>signed(Math.round(t*(max-min))))
 })
 const chart=computed(()=>series.value.map(v=>v.x+','+v.y).join(' '))
 const lastCleanup=(ts:number)=>{
  if(!ts)return '—'
  const dt=new Date(ts*1000)
  if(dt.toDateString()!==new Date().toDateString())return date(ts)
  const day=new Intl.RelativeTimeFormat(locale.value,{numeric:'auto'}).format(0,'day')
  return day.charAt(0).toLocaleUpperCase(locale.value)+day.slice(1)+' · '+dt.toLocaleTimeString(locale.value,{hour:'2-digit',minute:'2-digit',hourCycle:'h23'})
 }
 const dateTicks=computed(()=>{
   const rows=series.value
   if(rows.length<2)return []
   const from=rows[0].ts,span=rows[rows.length-1].ts-from
   const fmt=new Intl.DateTimeFormat(locale.value,span<86400?{hour:'2-digit',minute:'2-digit',second:span<360?'2-digit':undefined}:{month:'short',day:'numeric'})
   const n=Math.min(6,Math.max(1,Math.floor(span/86400)))
   return Array.from({length:n+1},(_,i)=>fmt.format(new Date(1000*(from+span*i/n))))
 })
 const areaIcons={db:'Database',docker:'Container',system:'Monitor',panel:'LayoutDashboard',php:'CodeXml',web:'Globe',backup:'Archive',journal:'ScrollText',tmp:'FileClock'}
 const blocks=computed(()=>splitMap(cats.value,tab.value==='home'))
 function scanNow(){
  if(ux.running||active.value||busy.value)return
  if(w.sel.length||boot.value.emergency||boot.value.limits?.full.blocked||!boot.value.roots.some(r=>r.path===scope.value)||job.value?.root!==scope.value){modal.value='scan';return}
  start('full')
 }
 const advice=computed(()=>cats.value.filter(([k,v])=>v>0).sort((a,b)=>Number(['Logs','Backups','aaPanel','Containers'].includes(b[0]))-Number(['Logs','Backups','aaPanel','Containers'].includes(a[0]))))
 const visible=computed(()=>{
   const out:any[]=[]
   function visit(rows:any[],depth:number,base:number){
    for(const r of rows){
     out.push({...r,depth,base})
     let b=branches.value[r.id]
     if(b&&depth<32){visit(b.rows,depth+1,r.size)
      if(b.count>b.rows.length)out.push({more:true,id:'more'+r.id,row:r,depth:depth+1})}
    }
   }
   visit(list.value.rows||[],0,list.value.parent?.size||job.value?.bytes);return out
 })
 async function toggle(r,more=false){
   if(!r.dir)return show(r)
   let b=branches.value[r.id]
   if(b&&!more){delete branches.value[r.id];return}
   const version=seq
   try{
    const data=await api('browse',{job:job.value.id,item:r.id,view:'tree',page:more?Math.ceil(b.rows.length/50):0,sort:sort.value,asc:asc.value?1:0})
    if(version!==seq)return
    branches.value[r.id]={rows:[...(more?b.rows:[]),...data.rows.filter(x=>x.id!==r.id)],count:data.count}
    if(!more&&el.clientWidth>850)show(r)
   }catch(e){fail(e)}
 }
 function pick(j){if(active.value)return;job.value=j;scope.value=boot.value.roots.some(r=>r.path===j.root)?j.root:'/';go('home')}
 const signed=(n:number)=>n==null?'—':(n>0?'+':n<0?'−':'')+bytes(Math.abs(n))
 const glyph=(r:any)=>r.dir?(branches.value[r.id]?'FolderOpen':'Folder'):/\.(zip|tar|gz|bz2|xz|7z)$/i.test(r.name)?'FileArchive':/\.(db|sql|ibd)$/i.test(r.name)?'Database':/\.(log|txt|err)$/i.test(r.name)?'FileText':'File'
 const iconsFor=(k:string)=>metadata[k]||metadata['Other']
 const colors=['#05af66','#4396ef','#ffb42c','#9673dc','#12b6bf','#ed8168','#788ea4','#98bf4f']
 const active=computed(()=>['running','queued'].includes(job.value?.state))
 const ready=computed(()=>job.value?.disk&&job.value?.state!=='failed'&&(!active.value||job.value?.elapsed>=1))
 const disk=computed(()=>job.value?.disk||boot.value.roots.find(x=>x.path===scope.value)||{})
 const pct=(v,t)=>t?Math.round(v/t*1000)/10:0
 const usage=computed(()=>pct(disk.value.used,disk.value.total))
 const cats=computed(()=>Object.entries(job.value?.categories||{}).sort((a:any,b:any)=>b[1]-a[1]))
 let timer:any,searchTimer:any,seq=0,gen=0
 function fail(e){err.value=e.message||'Cannot connect to aaPanel. Check session.'}
 async function init(){
  err.value='';loading.value=true
  try{boot.value=await api('bootstrap');latest();scope.value=boot.value.roots.some(r=>r.path===job.value?.root)?job.value.root:boot.value.roots[0]?.path||'/';poll();ux.send()}catch(e){fail(e)}finally{loading.value=false}
 }
 function poll(){
  clearTimeout(timer)
  if(disposed||!active.value)return
  let id=job.value.id
  timer=setTimeout(async()=>{try{let r=await api('job_status',{job:id});if(job.value?.id!==id)return;job.value=r
    if(!active.value){stop.value=false;boot.value=await api('bootstrap');latest();go('home');ux.send();if(['tree','files'].includes(tab.value))fetchRows()}
  }catch(e){fail(e)}poll()},1500)
 }
 async function start(mode,subdir=0){
  if(busy.value||active.value||ux.dirty&&tab.value==='settings'&&!window.confirm(tr('Unsaved changes')+' · '+tr('Discard')+' + '+tr('New scan')+'?'))return
  if(ux.dirty&&tab.value==='settings')ux.discard()
  busy.value=true;err.value=''
  const lim=boot.value.limits?.[mode]
  const risk=lim&&lim.estimate>lim.available
  if(risk&&!window.confirm('Previous index: '+bytes(lim.estimate)+'. Available: '+bytes(lim.available)+'. Scan may be incomplete and older scans may be removed. Continue?')){busy.value=false;return}
  try{job.value=await api('start_scan',{root:scope.value,mode,acceptPartial:risk?'YES':'',...(subdir?{subdir,job:job.value.id}:{})});modal.value='';go('home');stop.value=false;poll();ux.send()}catch(e){fail(e)}finally{busy.value=false}
 }
 async function cancel(){try{await api('cancel_job',{job:job.value.id});stop.value=true}catch(e){fail(e)}}
 const svc=ref<any>(null),serviceNote=ref(''),needle=ref(''),group=ref('images'),selected=ref<any>(null)
 const siteOrder=ref('size')
 const matches=computed(()=>((tab.value==='sites'?svc.value?.rows:svc.value?.[group.value])||[]).filter(r=>(group.value!=='images'||tab.value!=='docker'||!hist.image||(hist.image==='free'?r.refs===0:hist.image==='tag'?r.name==='Untagged':r.refs>0))&&[r.name,r.id,r.hint?.app,r.fullId,r.path,r.info,r.project,...(r.aliases||[])].join(' ').toLowerCase().includes(needle.value.toLowerCase())).sort((a,b)=>tab.value==='sites'&&siteOrder.value==='growth'?(b.delta??-Infinity)-(a.delta??-Infinity):0))
 const site=computed(()=>selected.value||matches.value[page.value*50])
 const rev=reactive(review(api,tab,job,fail,modal,active,r=>w.status(r)))
 const hist=historyTools(api,boot,job,rev,fail,go,tab,site)
 async function loadService(path='',offset=0,restoreId=null){
  const n=++seq
  loading.value=true;svc.value=null;serviceNote.value='';selected.value=null;page.value=offset
  try{
   const method=tab.value==='docker'?'docker_stats':tab.value
   const data=await api(method,{job:job.value.id,path,page:offset,...(method==='compare'&&hist.chosen.length?{before:hist.chosen[0],after:hist.chosen[1]}:{})})
   if(n!==seq)return
   if(method==='docker_stats'&&!data?.unavailable&&
      (!['images','containers','volumes','projects','cache'].every(k=>Array.isArray(data?.[k]))||
       data.images.some(x=>!x||typeof x.fullId!=='string'||typeof x.name!=='string'))){
     serviceNote.value=tr('Incomplete Docker data. Refresh to try again.')
     return
   }
   if(data.unavailable)serviceNote.value=data.unavailable
   else {
    svc.value=data
    if(restoreId&&tab.value==='sites')selected.value=matches.value.find(x=>x.id===restoreId)||null
    if(tab.value!=='compare'&&page.value*50>=matches.value.length)page.value=0
   }
  }catch(e){if(n===seq)serviceNote.value=e.message||'Could not read data.'}
  finally{if(n===seq)loading.value=false}
 }

 const ux=extras(api,job,boot,rev,go)
 const repo='https://github.com/Lipskus/aapanel-diskpeek'
 const up=reactive<any>({
  links:[['GitHub',repo],['Release notes',repo+'/releases'],['Report a bug',repo+'/issues/new'],['Buy me a coffee','https://buycoffee.to/lipskus']],
  data:null,busy:'',error:'',
  async run(actionName){
   if(up.busy)return
   up.busy=actionName;up.error=''
   try{
    const until=Date.now()+67000
    up.data=await api('updates',{actionName,version:up.data?.latest||''})
    const id=up.data.requestId
    let delay=500
    while(up.data.pending&&!disposed){
     if(Date.now()>until)throw Error('Update status unknown. Refresh before retrying.')
     await new Promise(resolve=>setTimeout(resolve,delay))
     delay=Math.min(3000,delay+500)
     if(disposed)return
     up.data=await api('updates',{actionName:'status'})
     if(up.data.requestId&&up.data.requestId!==id)throw Error('Another update started. Refresh status.')
    }
   }
   catch(e){up.error=e.message||'Update service unavailable. Refresh to check status.'}
   finally{up.busy=''}
  },
  settings(){modal.value='';go('settings');ux.section='About DiskPeek'},
  async startup(){
   await up.run('startup')
   const data=up.data
   if(up.error||data?.error||disposed||!data?.available||data.mode!=='notify'||tab.value!=='home'||active.value||ux.running||ux.dialog||modal.value||busy.value)return
   try{if(Number(localStorage.getItem('diskpeek.later.'+data.latest))>Date.now())return}catch{}
   modal.value='update'
  },
  later(){try{localStorage.setItem('diskpeek.later.'+up.data.latest,String(Date.now()+86400000))}catch{}modal.value=''},
  retention(event){
   const enabled=event.target.checked
   event.target.checked=!!up.data.retention
   if(enabled&&!window.confirm(tr('Keep the two most recent registered backups and permanently remove older unchanged copies after successful updates?')))return
   up.run(enabled?'keep_two':'keep_all')
  },
  mode(key){
   if(up.data.mode===key)return
   if(key==='notify'){up.run('notify');return}
   const on=key==='auto'
   if(!on||window.confirm(tr('Allow DiskPeek to download and install stable GitHub releases as root every day without further confirmation?')))up.run(on?'enable':'disable')
  },
  async install(){
   if(window.confirm(tr('Install update')+' · DiskPeek '+up.data.latest+' · GitHub? '+tr('Reopen DiskPeek after installation.'))){await up.run('install');if(up.data?.current!==__DP_VERSION__&&!up.error)up.settings()}
  }
 })
 watch(()=>tab.value==='settings'&&ux.section==='About DiskPeek',show=>{if(show)up.run('status')})
 const w=wizard(api,job,boot,ux,tab,go,bytes,modal)
 watch(()=>rev.data?.protected?.join('|')+'#'+rev.data?.later?.join('|'),(v,prev)=>{if(prev!=='undefined#undefined'&&v!=='undefined#undefined'&&w.ready&&w.current&&!ux.running)w.analyze(false,true)})
 let lastFocus:HTMLElement|null=null
 watch(()=>w.preview,async(next,prev)=>{
  if(next)lastFocus=shadow.activeElement as HTMLElement
  const origin=lastFocus
  await nextTick()
  if(disposed||w.preview!==next)return
  if(next)el.querySelector<HTMLElement>('.details15 button')?.focus({preventScroll:true})
  else if(prev&&origin?.isConnected)origin.focus({preventScroll:true})
 })
 const outside=ref(false),partFilter=ref(''),areaFilter=ref(''),moreMenu=ref(false),back=ref<any>(null)
 function trapImage(e){
  const btns=Array.from(el.querySelectorAll<HTMLElement>('.details15 button:not(:disabled)'))
  if(e.shiftKey&&shadow.activeElement===btns[0]){e.preventDefault();btns[btns.length-1]?.focus()}
  if(!e.shiftKey&&shadow.activeElement===btns[btns.length-1]){e.preventDefault();btns[0]?.focus()}
 }
 function closeDetail(){const id=detail.value?.item?.id;gen++;detail.value=null;setTimeout(()=>el.querySelector<HTMLElement>('[data-item="'+id+'"] .name')?.focus(),0)}
 async function locate(id){
  const n=++seq,j=job.value.id
  try{
   const d=await api('details',{item:id,job:j})
   if(n!==seq||job.value.id!==j||!d.item)return
   if(tab.value==='files')back.value={j,outside:outside.value,area:areaFilter.value,part:partFilter.value,q:q.value,kind:kind.value,owner:owner.value,minimum:minimum.value,ext:ext.value,since:since.value,extra:extra.value,sort:sort.value,asc:asc.value,page:page.value,id,top:el.querySelector('.results .scroll')?.scrollTop||0}
   go('tree',true);parent.value=d.item.parent||1;page.value=d.folderPage||0;await fetchRows(id)
  }catch(e){if(n===seq)fail(e)}
 }
 const returnView=ref('')
 const originNames={areas:'Analyzer',files:'Files',tree:'Directories',docker:'Docker',sites:'Sites',backup:'Backups',data:'Databases',logs:'Logs',panel:'aaPanel',system:'System',web:'PHP and web',map:'Disk map',compare:'Scan comparison'}
 watch(()=>job.value?.id,()=>{returnView.value=''})
 const contexts=new Map(),services=new Map()
 let source=''
 const contextKey=(view)=>[job.value?.id,view,view==='compare'?hist.chosen.join(','):''].join(':')

 function go(t,skip=false){
  if(tab.value==='settings'&&t!=='settings'&&ux.dirty&&!window.confirm(tr('Unsaved changes')+' · '+tr('Discard')+'?'))return
  if(tab.value==='settings'&&t!=='settings'&&ux.dirty)ux.discard()
  if(t==='wizard'&&tab.value!=='wizard')returnView.value=originNames[tab.value]?tab.value:''
  moreMenu.value=false;w.preview=null;if(t!=='wizard')w.pane=false
  if(t==='plan'){if(!w.current&&good.value&&!active.value){if(!window.confirm('Cleanup requires a different full scan. Switch from '+(job.value?.root||'/')+' · '+date(job.value?.created)+' to '+good.value.root+' · '+date(good.value.created)+'?'))return;job.value=good.value;go('home');setTimeout(()=>w.openPlan(),20);return}w.openPlan();return}
  if(source===job.value?.id&&['sites','docker','compare'].includes(tab.value)){
   services.set(contextKey(tab.value),{needle:needle.value,group:group.value,selected:selected.value?.id,page:page.value,path:svc.value?.path||'',image:hist.image})
  }
  if(source===job.value?.id&&!skip&&['files','tree'].includes(tab.value)&&job.value){
   contexts.set(contextKey(tab.value),{j:job.value.id,parent:parent.value,outside:outside.value,area:areaFilter.value,part:partFilter.value,q:q.value,kind:kind.value,owner:owner.value,minimum:minimum.value,ext:ext.value,since:since.value,extra:extra.value,sort:sort.value,asc:asc.value,page:page.value,id:detail.value?.item?.id,top:el.querySelector('.results .scroll')?.scrollTop||0})
  }
  const saved=t==='files'&&tab.value==='tree'&&back.value?.j===job.value?.id?back.value:!skip&&contexts.get(contextKey(t))?.j===job.value?.id?contexts.get(contextKey(t)):null
  if(t!=='tree')back.value=null
  ux.msg='';if(['settings','progress','quarantine','plan'].includes(t))ux.send()
  if(t==='home'&&rev.data&&rev.data.job!==job.value?.id)rev.data=null
  rev.enter(t)
  svc.value=null;serviceNote.value='';needle.value='';group.value='images';selected.value=null
  seq++;gen++;clearTimeout(searchTimer);tab.value=t;detail.value=null;list.value={rows:[]};parent.value=1;sort.value='size';asc.value=false;q.value=kind.value=owner.value=ext.value=since.value=minimum.value='';page.value=0;loading.value=false
  branches.value={};extra.value=false;areaFilter.value='';partFilter.value='';outside.value=false
  if(saved){parent.value=saved.parent||1;outside.value=saved.outside;areaFilter.value=saved.area;partFilter.value=saved.part||'';q.value=saved.q;kind.value=saved.kind;owner.value=saved.owner;minimum.value=saved.minimum;ext.value=saved.ext;since.value=saved.since;extra.value=saved.extra;sort.value=saved.sort;asc.value=saved.asc;page.value=saved.page;fetchRows(saved.id,saved.top)}
  else if(!skip&&(t==='tree'||t==='files'))fetchRows()
  source=job.value?.id
  if(['sites','docker','compare'].includes(t)){
   const memory=services.get(contextKey(t))
   if(memory){needle.value=memory.needle;group.value=memory.group;if(t==='docker')hist.image=memory.image}
   loadService(memory?.path||'',memory?.page||0,memory?.selected)
  }
  el.querySelector('main')?.scrollTo(0,0)
 }
 async function fetchRows(target=0,top=-1){
  const n=++seq;loading.value=true;err.value=''
  try{const data=await api('browse',{job:job.value.id,item:parent.value,view:tab.value,area:areaFilter.value,part:partFilter.value,outside:outside.value?1:0,page:page.value,sort:sort.value,asc:asc.value?1:0,q:q.value,minimum:minimum.value,owner:owner.value,ext:ext.value,since:since.value?Math.floor(Date.parse(since.value)/1000):'',kind:kind.value})
  if(n===seq){
    list.value=data;branches.value={}
    if(target){
     const match=data.rows.find(r=>r.id===target)
     if(!match){err.value='Object not found in this scan.';return}
     if(top<0||el.clientWidth>850)await show(match)
     setTimeout(()=>{if(n!==seq)return;const sc=el.querySelector('.results .scroll');if(sc&&top>=0)sc.scrollTop=top;const node=el.querySelector<HTMLElement>('[data-item="'+target+'"] .name');node?.focus({preventScroll:true});node?.scrollIntoView({block:'nearest'})},45)
    }else if(el.clientWidth>850&&data.rows?.length)show(data.rows[0])
    else detail.value=null
   }}catch(e){if(n===seq){gen++;detail.value=null;list.value={rows:[],count:0};fail(e)}}finally{if(n===seq)loading.value=false}
 }
 function resetFilters(){
  q.value=kind.value=owner.value=minimum.value=ext.value=since.value=areaFilter.value=partFilter.value=''
  outside.value=false;extra.value=false;page.value=0;clearTimeout(searchTimer);fetchRows()
 }
 function filter(){clearTimeout(searchTimer);gen++;detail.value=null;page.value=0;searchTimer=setTimeout(fetchRows,350)}
 function files(k,area='',protectedOnly=false,part=''){go('files',true);partFilter.value=part;outside.value=protectedOnly;areaFilter.value=area;kind.value=k;fetchRows()}
 function folder(n){tab.value='tree';kind.value=owner.value=minimum.value=ext.value=since.value='';parent.value=n||1;page.value=0;q.value='';detail.value=null;gen++;fetchRows()}
 async function show(row){const token=++gen;try{const d=await api('details',{item:row.id,job:job.value.id});if(gen===token){detail.value=d;if(el.clientWidth<=850)el.querySelector("main")?.scrollTo(0,0)}}catch(e){fail(e)}}
 function ordering(k){asc.value=sort.value===k?!asc.value:k==='name';sort.value=k;page.value=0;fetchRows()}
 const format=ref('md'),privacy=ref('smart'),reports=ref<any>({}),reportBusy=ref(false)
 let reportSequence=0
 const output=computed(()=>reports.value[format.value==='md'?'text':format.value]||'')
 watch(modal,(next,prev)=>{if(['scan','sub'].includes(next)||['scan','sub'].includes(prev))err.value='';if(prev==='report'&&next!=='report'){w.cancelExport();reportSequence++;reports.value={};reportBusy.value=false;privacy.value='smart'}})
 async function preview(level:any='smart'){
   const n=++reportSequence,id=job.value.id
   if(typeof level!=='string'){level='smart';format.value='md'}
   privacy.value=level;reports.value={};reportBusy.value=true;err.value=''
   if(level==='confirm'){modal.value='report';reportBusy.value=false;return}
   try{
    const r=await api('report',{job:id,...w.policy,privacy:level,consent:level==='full'?'LOCAL':''})
    if(n===reportSequence&&job.value?.id===id){reports.value=r;modal.value='report'}
   }catch(e){if(n===reportSequence)fail(e)}finally{if(n===reportSequence)reportBusy.value=false}
 }
 function download(){if(!output.value||reportBusy.value)return;downloadFile(job.value.id.slice(0,8)+'-'+privacy.value,format.value,output.value)}
  async function clipboard(path){try{await navigator.clipboard.writeText(path);copy.value='Copied';setTimeout(()=>copy.value='',1800)}catch{window.prompt(tr('Copy path'),path)}}
 let dialogOrigin:any
 watch(()=>modal.value||ux.dialog,(val,old)=>{
  if(val&&!old)dialogOrigin=shadow.activeElement
  setTimeout(()=>{
   if(!val){dialogOrigin?.focus();return}
   const d=el.querySelector<HTMLElement>('.shade .dialog')
   if(!d)return
   d.setAttribute('role','dialog');d.setAttribute('aria-modal','true');d.setAttribute('aria-label',d.querySelector('h2')?.textContent||'DiskPeek')
   d.tabIndex=-1;d.focus()
  },10)
 })
 el.addEventListener('keydown',e=>{
  if(e.key!=='Tab'||w.preview)return
  const d=el.querySelector('.shade .dialog');if(!d)return
  const items=Array.from(d.querySelectorAll<HTMLElement>('button:enabled,input:enabled,select:enabled,textarea:enabled,[href]')).filter(x=>x.offsetWidth)
  if(!items.length){e.preventDefault();return}
  const index=items.indexOf(shadow.activeElement as HTMLElement)
  if(index<0||e.shiftKey&&index===0||!e.shiftKey&&index===items.length-1){e.preventDefault();items[e.shiftKey?items.length-1:0].focus()}
 })
 init().then(()=>{if(boot.value.roots.length)up.startup()})
 onUnmounted(()=>{disposed=true;client.close();shell.cleanup();clearTimeout(timer);clearTimeout(searchTimer)})
 return {...shell,lastCleanup,dateTicks,areaIcons,returnView,originNames,up,tr,locale,direction,good,axis,w,plural,outside,partFilter,areaFilter,moreMenu,back,locate,trapImage,closeDetail,hist,privacy,reportBusy,format,output,ux,rev,svc,serviceNote,needle,group,siteOrder,selected,matches,site,loadService,days,extra,branches,navigation,series,chart,blocks,advice,visible,toggle,pick,signed,glyph,iconsFor,ext,since,boot,job,tab,scope,scanNow,modal,err,loading,busy,list,detail,parent,page,sort,asc,q,minimum,kind,owner,md,copy,stop,bytes,num,date,state,colors,active,ready,disk,usage,pct,cats,init,start,cancel,go,fetchRows,resetFilters,filter,files,folder,show,ordering,preview,download,clipboard}
}})
// Match the available area to the rendered locale and font, including zoom.
function fitTile(tile){
 const label=tile.querySelector('b'),size=tile.querySelector('span')
 tile.classList.remove('symbolOnly','shortSize')
 if(label.scrollWidth>label.clientWidth+1 || tile.scrollHeight>tile.clientHeight+1 || label.scrollHeight>label.clientHeight+1)tile.classList.add('symbolOnly')
 else if(size.scrollWidth>size.clientWidth+1)tile.classList.add('shortSize')
}
app.directive('fit',{
 mounted(tile){tile.fit=new ResizeObserver(()=>fitTile(tile));tile.fit.observe(tile)},
 updated:fitTile,
 unmounted(tile){tile.fit.disconnect()}
})
app.component('Ico',(props:any)=>h(icons[props.n],{size:props.s||16,strokeWidth:1.9}))
app.mount(el)
function destroy(){ob.disconnect();window.removeEventListener('pagehide',destroy);if(!disposed)app.unmount()}
const ob=new MutationObserver(()=>{if(!root.isConnected)destroy()})
window.addEventListener('pagehide',destroy,{once:true})
ob.observe(document.body,{childList:true,subtree:true})
