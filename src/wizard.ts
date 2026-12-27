import {downloadFile,localConsent} from './exports'
import {locale} from './i18n'
import {reactive,watch,onUnmounted} from 'vue'
const specs=[
 ['apt','Package','APT packages','.deb installers older than 7 days','Version installed on this system','APT lock checked','Only installer copies are removed. Reinstallation may require a download.'],
 ['web','Layers','Expired web cache','Nginx cache older than 14 days','Format and expiration checked','Stale copy grace period passed','The server can regenerate cache entries.'],
 ['temp','Files','Temporary files','APT working files older than 14 days','Owner and directory verified','No open files detected','Recognized temporary APT files only. Other files in /tmp remain protected.'],
 ['man','FileText','Man page cache','Man pages · over 30 days','catman cache identified','gzip format verified','Generated pages in /var/cache/man only.'],
 ['aptcache','Package','APT cache','pkgcache and srcpkgcache · over 30 days','APT directory verified','Archive lock checked','APT can regenerate these files. Package lists and dpkg database remain protected.'],
 ['piphttp','Package','pip HTTP cache','HTTP v2 archives · over 30 days','Root cache layout verified','ZIP header recognized','Installation may require another download.'],
 ['metadata','Archive','Composer metadata','Repository cache · over 30 days','Known root cache directory','JSON prefix recognized','Composer may need to reconnect to the repository.'],
 ['pip','Package','pip packages','Local wheel files · over 90 days','Wheel store identified','ZIP header verified','Before deleting, check whether you can rebuild or download the package.'],
 ['composer','Archive','Composer archives','ZIP cache · over 90 days','Cache location confirmed','Archive header verified','Verify access to package sources, especially private repositories.'],
 ['npm','ScrollText','npm logs','Debug logs · over 90 days','npm filename verified','No open files','Keep logs needed for diagnostics or audits.'],
 ['panel','PanelsTopLeft','aaPanel logs','Rotated · over 90 days','Panel directory verified','gzip file identified','Excludes monitoring database. Check retention requirements.'],
 ['crash','Info','systemd dumps','Zstandard archives · over 90 days','Dump pattern recognized','Zstandard format verified','Make sure crash diagnostics are complete.'],
 ['docker','Container','Docker images','No linked containers','ID and available tags verified','No running or stopped containers','Image deletion is irreversible. Verify download or rebuild options. Missing tag or digest requires individual confirmation. Only verified unique layers count.'],
 ['logs','ScrollText','Archived logs','Rotated · over 90 days','Compressed web log detected','No open files detected','Check retention requirements. Permanent deletion without quarantine.'],
 ['backup','Archive','Old backups','Site backups older than 30 days','Newer archives counted','Archive format recognized','Headers cannot prove completeness. Test restoration of a newer backup.'],
 ['dbarchive','ScrollText','Archived database logs','Rotated','Extension and compression verified','Excludes active logs and binlogs','MySQL and MariaDB .err and .log archives. Deletion is permanent.'],
 ['journal','ScrollText','systemd journals','Local journal archives','Local directory verified','journalctl available','Systemd selects archives by retention. Active journals remain. Savings are measured after execution.'],
 ['account','Package','User cache','pip and Composer archives, npm logs, temporary Yarn and pnpm files · 90 days','Owner matches /home account','Deletion with account privileges','Verify download availability. Shared package stores remain protected.'],
]
export function wizard(api,job,boot,ux,tab,go,bytes,modal){
 let ticket=0,exportId=0,dead=false
 const draftKey=()=> 'diskpeek18:'+job.value?.id
 const sum=rows=>rows.reduce((n,r)=>n+r.estimate,0)
 const w:any=reactive({
  paged:false,moreFiles:false,cursor:0,offset:0,cursors:[0],exporting:false,exportError:'',paging:false,
  probe:{},
  async checkFile(file){
   if(!w.current||!w.ready||ux.running||w.working||w.paging||w.probe.busy||file.dir)return
   const gen=ticket
   w.probe={id:file.id,busy:true}
   try{
    const result=await api('operations',{operation:'wiz_item',item:file.id,job:job.value.id,...w.policy})
    if(gen!==ticket||dead||file.id!==w.probe.id)return
    if(result.row&&String(file.id)!==result.row.key)throw Error('Refresh the scan.')
    w.probe={id:file.id,...result}
   }catch(e){if(gen===ticket&&file.id===w.probe.id)w.probe={id:file.id,why:e.message}}
  },
  addChecked(file){
   const row=w.probe.row
   if(!row||w.probe.id!==file.id||w.row(file)||!w.ready||ux.running||w.working||w.paging||!w.current)return
   if(w.sel.length>=500){window.alert('Limit of 500 items. Remove another item from the plan.');return}
   w.rows.push(row);w.change(row);w.probe={}
   w.snapshot=w.rows.slice()
   w.summary.eligibleFiles+=row.estimate
   w.summary.protectedFiles=Math.max(0,job.value.bytes-w.summary.eligibleFiles)
  },
  async pageFiles(next){
   if(w.paging||w.working||w.loading||w.approval)return
   const gen=ticket
   w.probe={};w.paging=true;w.error=''
   try{
    const from=next?w.cursor:w.cursors[w.cursors.length-2]
    const result=await api('operations',{operation:'wiz_files',job:job.value.id,...w.policy,paged:'1',cursor:from,extended:'YES'})
    if(dead||gen!==ticket)return
    if(result.page.more&&result.page.cursor<=from)throw Error('Analysis stalled.')
    // A changed file must never inherit approval from an older token.
    const live=new Set(result.rows.map(r=>r.token))
    const end=result.page.more?result.page.cursor:Infinity
    const invalid=new Set(w.chosen.filter(r=>!r.image&&!live.has(r.token)&&
     (r.service?!result.page.more:Number(r.key)>from&&Number(r.key)<=end)).map(r=>r.token))
    const keep=w.rows.filter(r=>r.image||(w.sel.includes(r.token)&&!invalid.has(r.token)&&!live.has(r.token)))
    w.rows=[...keep,...result.rows]
    if(invalid.size){
     w.sel=w.sel.filter(k=>!invalid.has(k))
     w.notice='Changed or unavailable items removed from the selection · '+invalid.size
    }
    w.excluded=result.page.excluded;w.series=result.page.series||[]
    w.cursor=result.page.cursor;w.moreFiles=result.page.more
    if(next)w.cursors.push(from);else w.cursors.pop()
    w.checked=result.page.checked;w.skipped=result.skipped;w.reasons=result.reasons;w.notes=result.notes
    Object.assign(w.stats,result.stats)
    w.snapshot=w.rows.slice();w.snapshotTime=Date.now()/1000
    w.summary.eligibleFiles=sum(w.rows.filter(r=>!r.service&&!r.image))
    w.summary.protectedFiles=Math.max(0,job.value.bytes-w.summary.eligibleFiles)
    w.limit=100;w.whyLimit=60
   }catch(e){w.error=e.message}finally{w.paging=false}
  },
  excluded:[],checked:0,limit:100,whyLimit:60,local:'',localIds:[],health:null,repair:'',healthMsg:'',healthBusy:false,
  get candidates(){return Object.values(job.value?.survey?.patterns||{}).reduce((n:number,r:any)=>n+r[0],0) as number},
  get manual(){return w.chosen.filter(r=>r.manual)},
  get localOK(){return w.manual.every(r=>w.localIds.includes(r.key))},
  get tagged(){return w.chosen.some(r=>r.image&&!r.manual)},
  get age(){const minutes=Math.max(0,Math.floor((w.now/1000-job.value?.created)/60));const rel=new Intl.RelativeTimeFormat(locale.value,{numeric:'auto',style:'short'});return minutes<1?rel.format(0,'second'):minutes<60?rel.format(-minutes,'minute'):minutes<1440?rel.format(-Math.floor(minutes/60),'hour'):rel.format(-Math.floor(minutes/1440),'day')},
  get percent(){return w.ready?100:Math.min(99,Math.floor(w.checked*100/Math.max(1,w.candidates)))},
  async diagnose(repair=false){
   w.healthBusy=true;w.healthMsg=''
   try{w.health=await api('operations',{operation:repair?'index_repair':'index_check',confirm:w.repair});w.repair=''
    if(repair)w.healthMsg='Damaged indexes isolated. Reopen the plugin and run a full scan.'}
   catch(e){w.healthMsg=e.message}finally{w.healthBusy=false}
  },
  cancelExport(){exportId++;w.exporting=false;w.exportError=''},
  async exportAnalysis(local=false){
   if(w.exporting)return
   local=local===true
   if(local&&!localConsent('docker'))return
   const exportTicket=ticket,serial=++exportId
   w.exportError=''
   let data=w
   if(w.paged){
    w.exporting=true
    try{
     const rows=w.rows.filter(r=>r.image),excluded=[],reasons={},notes=[]
     let cursor=0,checked=0,skipped=0
     for(;;){
      const result=await api('operations',{operation:'wiz_files',job:job.value.id,...w.policy,paged:'1',cursor,extended:'YES'})
      if(dead||ticket!==exportTicket||serial!==exportId)return
      rows.push(...result.rows);excluded.push(...result.page.excluded);notes.push(...result.notes)
      checked+=result.page.checked;skipped+=result.skipped
      for(const [k,n] of Object.entries(result.reasons))reasons[k]=(reasons[k]||0)+Number(n)
      if(!result.page.more)break
      if(cursor>=result.page.cursor)throw Error('Export stalled.')
      cursor=result.page.cursor
     }
     const fileCounts={eligible:rows.filter(r=>!r.service&&!r.image).length,protected:0,needed:0,unknown:0}
     for(const r of excluded)fileCounts[r.status||'unknown']++
     const eligibleFiles=sum(rows.filter(r=>!r.service&&!r.image))
     data={rows,excluded,checked,skipped,notes,reasons,fileCounts,summary:{...w.summary,eligibleFiles,protectedFiles:Math.max(0,job.value.bytes-eligibleFiles)}}
    }catch(e){if(serial===exportId)w.exportError=e.message;return}finally{if(serial===exportId)w.exporting=false}
   }
   const selected=new Set(w.sel), stats=w.stats, safe=new Set(w.groups.filter(g=>g.safe).map(g=>g.id))
   const included=data.rows.filter(r=>selected.has(r.token))
   const doc={missingSelections:selected.size-included.length,version:__DP_VERSION__,utc:new Date().toISOString(),scanUTC:new Date(job.value.created*1000).toISOString(),mode:'unified',policy:{...w.policy},
    fileCounts:data.fileCounts,privacy:local?'local-docker':'anonymous',checked:data.checked,candidates:w.candidates,skipped:data.skipped,reasons:data.reasons,summary:data.summary,selectedBytes:sum(included),
    docker:{inventory:local?w.catalog:undefined,images:stats.images,unused:stats.unused,stopped:stats.stopped,buildBytes:stats.buildBytes,blocked:(stats.blockedImages||[]).map((r,i)=>({id:i+1,reason:r.why,size:r.size}))},
    growth:(stats.growth||[]).map(({id,delta,seconds})=>({id,delta,seconds})),
    notes:data.notes.map(n=>n.startsWith('APT simulation')?n.split('automatic removal.')[0]+'automatic removal.':n),
    rows:data.rows.map((r,i)=>({id:r.image?'image-'+(i+1):r.key,imageId:local&&r.image?r.key:undefined,group:r.group,origin:r.origin,manual:r.manual,mode:safe.has(r.group)?'safe':'advanced',action:r.action,size:r.size,otherDisk:!!r.otherDisk,estimate:r.otherDisk||r.service||r.image&&r.unique==null?null:r.estimate,selected:selected.has(r.token)})),
    excluded:data.excluded.map(({key,group,size,why,status})=>({id:key,group,size,why,status}))}
   downloadFile(job.value.id.slice(0,8)+(local?'-local-docker':'-analysis'),'json',JSON.stringify(doc,null,2))
  },
  policy:{days:90,backupDays:30,keep:3,journalDays:30},periods:[7,14,30,60,90,180,365],summary:{},
  areaId:'',reasons:{},stats:{},step:1,rows:[],sel:[],loading:false,working:false,error:'',notes:[],skipped:0,cap:null,phase:0,goal:0,focus:'apt',now:Date.now(),began:0,elapsed:0,approval:'',until:0,word:'',consent:false,restore:false,retention:false,rebuild:false,showAll:false,runId:'',target:0,ready:false,
  names:['Selection','Plan check','Result'],
  showEmpty:false,reviewFilter:'unknown',series:[],
  get fileCounts(){
   const counters={eligible:w.rows.filter(r=>!r.service&&!r.image).length,needed:0,protected:0,unknown:0}
   for(const r of w.excluded)counters[r.status||'unknown']++
   return counters
  },
  get sections(){return [['eligible','Eligible'],['needed','Still needed'],['protected','Protected by rules'],['unknown','Not checked']]},
  get reviewRows(){return w.reviewFilter==='eligible'?w.rows.filter(r=>!r.image&&!r.service):w.excluded.filter(x=>x.status===w.reviewFilter)},
  get reviewReasons(){const m=new Map();for(const r of w.reviewRows){const label=r.why||r.label;m.set(label,(m.get(label)||0)+1)}return Array.from(m)},
  get seriesList(){
   const selected=new Set(w.chosen.filter(r=>r.group==='backup').map(r=>r.key)),reasons=new Map(w.excluded.filter(r=>r.group==='backup').map(r=>[r.key,r.why]))
   const groups=new Map()
   for(const x of w.series){if(!groups.has(x.series))groups.set(x.series,[]);groups.get(x.series).push({...x,remove:selected.has(x.key),why:reasons.get(x.key)})}
   return Array.from(groups,([name,list])=>({name,list:list.sort((a,b)=>b.mtime-a.mtime),keep:list.filter(x=>!x.remove).length,remove:list.filter(x=>x.remove).length})).sort((a,b)=>b.remove-a.remove)
  },
  hintTitle(x){return ({history:'Saved tag',registry:'Repository',metadata:'Image metadata',weak:'Weak hint',unknown:'No data'})[x?.level]||'No data'},
  get modeTotal(){return w.estimate},
  get nonEmpty(){return w.shown.filter(g=>g.rows.length||g.id==='docker'&&w.catalog.length)},
  get inactive(){return w.shown.filter(g=>!g.rows.length&&!(g.id==='docker'&&w.catalog.length))},
  get categories(){return w.showEmpty?[...w.nonEmpty,...w.inactive]:w.nonEmpty},
  pane:false,preview:null,mode:'all',search:'',extended:false,notice:'',draft:[],snapshot:[],snapshotTime:0,
  get catalog(){const reasons=new Map((w.stats.blockedImages||[]).map(b=>[b.key,b.why]));return (w.stats.inventory||[]).map(x=>({...x,why:reasons.get(x.key)}))},
  get objects(){return w.focus==='docker'?w.catalog.filter(x=>w.mode==='all'||(w.mode==='blocked'?!!x.why:!x.why)).filter(x=>(x.path+x.key+(x.hint?.app||'')).toLowerCase().includes(w.search.toLowerCase())):[]},
  row(x){return x.fullId||x.image||x.refs!==undefined?w.rows.find(r=>r.image&&r.key===(x.fullId||x.key)):w.fileIndex.get(String(x.id))},
  get excludedIndex(){return new Map(w.excluded.map(r=>[r.key,r]))},
  get fileIndex(){return new Map(w.rows.filter(r=>!r.service&&!r.image).map(r=>[r.key,r]))},
  status(r){
   if(r.protected)return 'Protected'
   if(r.deferred)return 'Deferred'
   if(!w.current)return 'Preview only'
   if(!w.ready)return w.loading?'Checking':'Not checked'
   if(w.selected(r))return 'In plan'
   if(w.row(r))return 'Review required'
   const x=w.excludedIndex.get(String(r.id))
   if(!x&&w.paged)return 'Not checked on this page'
   return x?({needed:'Needed',protected:'Protected',unknown:'Not checked'})[x.status]:r.action==='Overview'?'Manual':'Outside cleanup rules'
  },
  get risky(){return w.planned.some(g=>!g.safe)},
  forecast(r){return r.otherDisk?'Other or unknown disk':r.service?'After execution':r.image&&r.unique==null?'Unknown':bytes(r.estimate)},
  selected(x){return w.sel.includes(w.row(x)?.token)},
  change(r){if(!r||w.working||ux.running||!w.ready)return;if(w.sel.length>=500&&!w.sel.includes(r.token)){window.alert('Limit of 500 items. Remove another item from the plan.');return}w.reset();if(w.sel.includes(r.token))w.sel=w.sel.filter(t=>t!==r.token);else if(w.sel.length<500)w.sel.push(r.token)},
  areaMode:'all',areaLimit:50,
  get areaRows(){return (w.areaMode==='skipped'?w.excluded:w.rows).filter(x=>x.area===w.area?.id)},
  areaView(){w.areaMode='all';w.areaLimit=50;setTimeout(()=>{const host=document.querySelector('#diskpeek02');if(host&&host.clientWidth<=980)host.shadowRoot?.querySelector('.areaDetail15')?.scrollIntoView({block:'start'})},30)},
  imagePlan(x){
   w.preview=null
   if(!w.selected(x)){w.choose(true,'docker');w.search=x.key;return}
   w.choose(true);w.pane=false
   setTimeout(()=>{
    const box=document.querySelector('#diskpeek02')?.shadowRoot?.querySelector<HTMLDetailsElement>('.selected27')
    if(!box)return
    box.open=true;box.querySelector('summary')?.focus({preventScroll:true});box.scrollIntoView({block:'center'})
   },90)
  },
  inspect(id){w.focus=id;w.pane=true;w.search='';w.mode='all';w.limit=100;w.preview=null;w.reveal()},
  reveal(){setTimeout(()=>{const root=document.querySelector('#diskpeek02')?.shadowRoot||document;const node=root.querySelector<HTMLElement>('.pick10.focused');if(!node)return;const box=node.parentElement;if(box)box.scrollTop+=node.getBoundingClientRect().top-box.getBoundingClientRect().top-50
    const aside=root.querySelector<HTMLElement>('.pane15>.aside10')
    if(aside&&aside.offsetWidth&&(!node.offsetWidth||aside.getBoundingClientRect().top>window.innerHeight-180))aside.scrollIntoView({block:'start'})},50)},
  choose(adv,focus=''){w.reset();w.showEmpty=false;w.reviewFilter=w.fileCounts.unknown?'unknown':w.fileCounts.protected?'protected':w.fileCounts.needed?'needed':'eligible';w.focus=focus||w.nonEmpty[0]?.id||'apt';w.limit=100;w.search='';w.mode='all';w.pane=!!focus;w.move(2);w.reveal()},
  openPlan(){if(ux.running)return w.resume();if(!w.current){modal.value='scan';return}w.analyze(true,true,w.planned[0]?.id||'')},
  get summaryRows(){return w.snapshot},
  get dashboardTotal(){return sum(w.snapshot)},
  get dashboardSafe(){return sum(w.snapshot.filter(x=>w.isStandard(x.group)))},
  get cards(){return w.groups.map(g=>{const rows=w.snapshot.filter(x=>x.group===g.id);return {...g,rows,value:sum(rows)}}).filter(g=>g.rows.length).sort((a,b)=>b.value-a.value).slice(0,4)},
  get ring(){
   const disk=job.value?.disk
   if(!disk||!disk.total)return ''
   const used=Math.min(100,disk.used*100/disk.total)
   return 'conic-gradient(var(--g) '+used+'%,var(--line) 0)'
  },
  get batches(){
    const t=w.task
    if(!t)return []
    return Array.from(new Set(t.steps.map(r=>r.group))).map(id=>{
     const list=t.steps.filter(r=>r.group===id),count=list.filter(r=>r.status==='Done').length
     const state=list.find(r=>['Checking','Running'].includes(r.status))?.status|| (count===list.length?'Done':list.some(r=>r.status==='Skipped')?'Skipped':'Pending')
     return {label:list[0].label,state,count,n:list.length}
    })
  },
  get current(){return job.value?.state==='done'&&job.value.wizard&&job.value.survey?.revision===14&&job.value.id===(boot.value.usable||boot.value.job?.id)&&!boot.value.emergency},
  get task(){return ux.task?.wizard?ux.task:null},
  get groups(){const chosen=new Set(w.sel);return specs.map(([id,icon,name,desc,a,b,note],idx)=>{
    const rows=w.rows.filter(r=>r.group===id),picked=rows.filter(x=>chosen.has(x.token))
    if(['logs','npm','panel','dbarchive'].includes(id))desc=(id==='npm'?'Debug logs':'Rotated')+' · over '+w.policy.days+' days'
    if(id==='backup')desc='Over '+w.policy.backupDays+' days · keep '+w.policy.keep+' per series'
    if(id==='journal')desc='Keep the last '+w.policy.journalDays+' days'
    const match=job.value?.survey?.patterns?.[id]
    const why=Object.keys(w.reasons).find(k=>k.startsWith(name+' · '))?.split(' · ').slice(1).join(' · ')
    const reason=id==='docker'&&w.stats.images==null?(w.stats.dockerError||'Not checked · scan / first'):why||(id==='docker'?(w.stats.unused?'Deletion requirements not verified':'No confirmed unreferenced images'):id==='journal'?'No eligible archives':match?'Check limit reached or verification incomplete':'No matching files')
    return {match,reason,id,idx,icon,name,desc,a,b,note,rows,picked,value:sum(rows),safe:w.isStandard(id)}
  })},
  get shown(){return w.groups},
  get popular(){return w.groups.filter(g=>g.rows.length).sort((a,b)=>b.value-a.value).slice(0,4)},
  get item(){return w.groups.find(g=>g.id===w.focus)||w.groups[0]},
  get chosen(){const set=new Set(w.sel);return w.rows.filter(r=>set.has(r.token))},
  get total(){return sum(w.rows)},get safe(){return sum(w.rows.filter(r=>w.isStandard(r.group)))},
  get estimate(){return sum(w.chosen)},get left(){return Math.max(0,Math.ceil((w.until-w.now)/1000))},
  isStandard(id){return boot.value.rules?.[id]?.standard??!!boot.value.standard?.includes(id)},
  get additions(){const keys=new Set(w.sel);return w.safeRows.filter(r=>!keys.has(r.token)).slice(0,Math.max(0,500-w.sel.length))},
  get exceptions(){return w.chosen.filter(r=>!w.isStandard(r.group)).length},
  get safeRows(){return w.rows.filter(r=>w.isStandard(r.group))},
  
  get planned(){return w.groups.filter(g=>g.picked.length)},
  get goalBytes(){return Math.round(Number(w.goal)*1073741824)||0},
  get hasLogs(){return w.chosen.some(r=>boot.value.rules?.[r.group]?.retention)},
  get areas(){return (job.value?.areas||[]).slice().sort((a,b)=>b.size-a.size)},
  get area(){return w.areas.find(x=>x.id===w.areaId)||w.areas[0]},
  get empty(){return w.ready&&!w.shown.some(g=>g.rows.length)},
  get permitted(){return w.current&&w.ready&&w.sel.length&&w.sel.length===w.chosen.length&&!!w.approval&&w.localOK&&ux.data.options.enabled&&(w.risky||w.consent)&&(!w.has('backup')||w.restore)&&(!w.hasLogs||w.retention)&&(!w.tagged||w.rebuild)&&(!w.risky||w.word==='EXECUTE')&&w.left>0&&!w.working},
  get done(){return w.task?.steps.filter(x=>x.status==='Done')||[]},
  get progress(){return w.task?Math.round(w.done.length*100/w.task.steps.length):0},
  get delta(){const t=w.task;return t?.before!=null&&(t.after??t.current)!=null?(t.after??t.current)-t.before:null},
  get time(){if(w.step===1&&!w.loading&&w.elapsed<1)return Math.max(1,Math.round(w.elapsed*1000))+' ms';const t=w.task;return w.clock(w.step<4?(w.loading?(w.now-w.began)/1000:w.elapsed):(t?.finished||w.now/1000)-(t?.created||w.now/1000))},
  get title(){return ['','Checking cleanup options','Choose items to remove','Review cleanup plan','Cleaning up',w.task?.state==='done'?'Cleanup complete':ux.states[w.task?.state]][w.step]},
  get subtitle(){return ['','Checking files, services and Docker images.','Select the items you want to remove.','Review each permanent action before confirming.','You can close the window. The task continues in the background.',w.task?.goal&&w.delta!=null?(w.delta>=w.task.goal?'Recovery target reached.':'Remaining to target '+bytes(w.task.goal-w.delta)+'.'):'Based on measured free space.'][w.step]},
  sum,has:k=>w.chosen.some(r=>r.group===k),
  clock(n){n=Math.max(0,Math.floor(n));return String(Math.floor(n/60)).padStart(2,'0')+':'+String(n%60).padStart(2,'0')},
  measure(n){return n==null?'—':(n<0?'−':n>0?'+':'')+bytes(Math.abs(n))},
  reset(){w.local='';w.localIds=[];w.word='';w.restore=w.retention=w.rebuild=w.consent=false;w.approval='';w.until=0;w.error='';w.showAll=false},
  move(step){w.step=step;go('wizard');if(step===3)setTimeout(()=>document.querySelector('#diskpeek02')?.shadowRoot?.querySelector<HTMLElement>('.stage10-3 footer button')?.focus({preventScroll:true}),10)},
  async analyze(interactive=false,adv=false,focus='',force=false){
   if(w.working||w.paging)return
   if(!w.current||ux.running){if(interactive){if(ux.running)w.resume();else modal.value='scan'}return}
   if(interactive&&!force&&w.ready&&w.extended){w.choose(adv,focus);return}
   if(w.ready)w.draft=w.chosen.slice()
   const token=++ticket,id=job.value.id
   w.probe={};w.reset();w.paged=w.moreFiles=false;w.cursor=0;w.cursors=[0];w.exportError='';w.checked=0;w.limit=100;w.whyLimit=60;w.series=[];w.excluded=[];w.phase=0;w.rows=[];w.ready=false;w.notes=[];w.summary={};w.reasons={};w.stats={};w.skipped=0;w.loading=true;w.began=Date.now()
   if(interactive)w.move(1)
   try{
    for(const operation of ['wiz_files','wiz_images']){
     const cursor=0
      const result=await api('operations',{operation,job:id,...w.policy,paged:'1',cursor,extended:'YES'})
      if(dead||token!==ticket)return
      const page=result.page
      for(const [k,n] of Object.entries(result.reasons))w.reasons[k]=(w.reasons[k]||0)+Number(n)
      Object.assign(w.stats,result.stats);w.rows.push(...result.rows);w.skipped+=result.skipped;w.notes.push(...result.notes);w.cap=result.cap
      w.series.push(...(page.series||[]));w.excluded.push(...page.excluded);w.checked+=page.checked
      if(operation==='wiz_files'){w.cursor=page.cursor;w.paged=w.moreFiles=page.more}
     w.phase++
    }
    if(w.paged){
     let ids=[]
     try{ids=JSON.parse(sessionStorage.getItem(draftKey()+':ids')||'[]')}catch{}
     if(w.draft.length)ids=w.draft.filter(r=>!r.service&&!r.image).map(r=>Number(r.key))
     if(Array.isArray(ids)&&ids.length){
      const extra=await api('operations',{operation:'wiz_files',job:id,...w.policy,paged:'1',restoreIds:JSON.stringify(ids.slice(0,500))})
      if(dead||token!==ticket)return
      const seen=new Set(w.rows.map(r=>r.token))
      let saved=[]
      try{saved=JSON.parse(sessionStorage.getItem(draftKey())||'[]')}catch{}
      const allowed=new Set(w.draft.length?w.draft.map(r=>r.token):Array.isArray(saved)?saved:[])
      w.rows.push(...extra.rows.filter(r=>allowed.has(r.token)&&!seen.has(r.token)))
     }
    }
    const eligible=sum(w.rows.filter(r=>!r.image&&!r.service))
    w.summary={detected:job.value.bytes,eligibleFiles:eligible,protectedFiles:Math.max(0,job.value.bytes-eligible),dockerEstimate:sum(w.rows.filter(r=>r.image))}
    const keys=new Set(w.rows.map(r=>r.token))
    let saved=[]
    try{saved=JSON.parse(sessionStorage.getItem(draftKey())||'[]')}catch{}
    w.sel=(w.draft.length?w.draft.map(r=>r.token):Array.isArray(saved)?saved:[]).filter(k=>keys.has(k)).slice(0,500)
    if(!w.draft.length&&w.sel.length)w.notice='Session selection restored. Check the plan before execution.'
    const lost=w.draft.filter(r=>!keys.has(r.token))
    if(lost.length)w.notice='Items excluded after checks ('+lost.length+'). '+lost.slice(0,3).map(r=>r.path).join(', ')
    w.draft=[];w.extended=true;w.ready=true
    if(w.step===2&&!w.nonEmpty.some(g=>g.id===w.focus))w.focus=w.nonEmpty[0]?.id||'apt'
    w.snapshot=w.rows.slice();w.snapshotTime=Date.now()/1000
    if(interactive&&tab.value==='wizard'&&w.step===1)w.choose(adv,focus)
   }catch(e){if(token===ticket)w.error=e.message||'Analysis failed.'}
   finally{if(token===ticket){w.loading=false;w.elapsed=(Date.now()-w.began)/1000}}
  },
  cancel(){ticket++;w.loading=false;go('home')},
  toggle(g){w.focus=g.id;const set=new Set(g.rows.map(x=>x.token));w.sel=w.sel.filter(k=>!set.has(k));if(!g.picked.length)w.sel.push(...g.rows.filter(r=>!r.manual).slice(0,500-w.sel.length).map(r=>r.token))},
  async check(){
   if(w.paging||!w.ready||!w.current||w.working||!w.sel.length||w.chosen.length!==w.sel.length||w.sel.length>500)return
   w.working=true;w.reset();w.notice=''
   const id=job.value.id,keys=JSON.stringify(w.sel)
   try{
    const r=await api('operations',{job:id,operation:'wiz_check',fileIds:JSON.stringify(w.chosen.filter(r=>!r.image&&!r.service).map(r=>Number(r.key))),...w.policy,keys,mode:w.risky?'advanced':'safe',images:w.has('docker')?'YES':''})
    if(id!==job.value.id||tab.value!=='wizard'||keys!==JSON.stringify(w.sel))return
    w.approval=r.approval;w.now=Date.now();w.until=w.now+r.ttl*1000;w.cap=r.cap;w.move(3)
   }catch(e){w.error=e.message;const m=w.error.match(/Changed plan items no\. ([0-9, ]+)/);if(m)w.error+=' '+m[1].split(',').map(i=>w.rows.find(r=>r.token===w.sel[Number(i)-1])?.path).join(', ')}finally{w.working=false}
  },
  async enable(){
   if(w.word!=='ENABLE'||w.working)return
   w.working=true
   try{
    const r=await api('operations',{operation:'options',options:JSON.stringify({enabled:true}),confirm:w.word})
    ux.data=r;ux.o.enabled=true
    w.word='';w.working=false
    if(tab.value==='wizard'&&w.step===3)await w.check()
   }catch(e){w.error=e.message}finally{w.working=false}
  },
  async run(){
   if(!w.permitted||w.working)return
   w.working=true;w.error=''
   try{
    const r=await api('operations',{operation:'wiz_run',local:w.manual.length&&w.localOK?'CONFIRMED':'',localIds:JSON.stringify(w.localIds.slice().sort()),job:job.value.id,approval:w.approval,goal:Math.max(0,w.goalBytes),consent:'YES',confirm:w.risky?w.word:'EXECUTE',restore:w.restore?'YES':'',retention:w.retention?'YES':'',rebuild:w.rebuild||w.manual.length&&!w.tagged&&w.localOK?'YES':''})
    try{sessionStorage.removeItem(draftKey());sessionStorage.removeItem(draftKey()+':ids')}catch{};ux.data.task=r.task;w.runId=r.task.id;w.ready=false;w.rows=[];w.sel=[];w.draft=[];w.snapshot=[];w.goal=0;w.reset();w.move(4);ux.send()
   }catch(e){
    const approval=w.approval
    w.approval='';w.error=e.message
    try{
     const state=await api('operations',{operation:'status'})
     if(state.task?.approval===approval&&approval){ux.data=state;w.runId=state.task.id;w.resume();ux.send()}
     else w.error+=' Check operation history before preparing another plan.'
    }catch{w.error+=' Status unavailable. Check history before attempting another action.'}
   }finally{w.working=false}
  },
  resume(){if(!w.task){go('progress');return}w.runId=w.task.id;w.move(ux.running?4:5)},
  report(){
   const t=w.task
   const text=['DiskPeek '+__DP_VERSION__+' · '+t.id,'Result: '+ux.states[t.state],'Free before: '+bytes(t.before),'Free after: '+bytes(t.after),'Change: '+w.measure(w.delta),'Estimated recovery: '+bytes(w.sum(t.steps)),...t.steps.map((r,i)=>'Object '+(i+1)+' · '+r.label+' · '+r.action+' · '+r.status+' · size '+bytes(r.size)+' · estimate '+(r.otherDisk||r.service||r.image&&r.unique==null?'unknown':bytes(r.estimate)))].join('\n')
   downloadFile(t.id.slice(0,8),'txt',text)
  }
 })
 watch(()=>[job.value?.id,job.value?.state,boot.value.job?.id],()=>{ticket++;w.probe={};w.reset();w.ready=false;w.extended=false;w.loading=false;w.rows=[];w.snapshot=[];w.sel=[];w.draft=[];w.notice='';w.goal=0;w.stats={};w.preview=null;w.pane=false;w.areaMode='all';if(w.current&&!ux.running)w.analyze()})
 watch(tab,(t,last)=>{if(t==='home'&&!ux.running&&w.current&&(last==='settings'||!w.ready&&!w.loading))w.analyze();if(t!=='wizard'&&w.step===3)w.reset()})
 watch(()=>ux.task?.state,()=>{if(w.task&&w.task.id===w.runId&&!ux.running&&tab.value==='wizard'&&w.step===4)w.move(5);if(!ux.running&&tab.value==='home'&&w.current)w.analyze()})
 watch(()=>w.sel.join(','),()=>{if(w.ready)try{sessionStorage.setItem(draftKey(),JSON.stringify(w.sel));sessionStorage.setItem(draftKey()+':ids',JSON.stringify(w.chosen.filter(r=>!r.service&&!r.image).map(r=>Number(r.key))))}catch{};if(w.approval)w.reset()},{flush:'sync'})
 watch(()=>JSON.stringify(ux.data.options),(_,old)=>{if(old&&w.ready&&!w.working&&!ux.running&&w.current){if(w.step===3)w.step=2;w.analyze(false,true)}})
 const timer=setInterval(()=>{w.now=Date.now()},1000)
 onUnmounted(()=>{dead=true;clearInterval(timer)})
 return w
}
