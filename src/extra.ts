import {reactive,onUnmounted,watch} from 'vue'
export function extras(api,job,boot,rev,go){
 let timer,dead=false
 const u:any=reactive({
  data:{alerts:[],quarantine:[],events:[],options:{}},o:null,section:'General',busy:false,msg:'',dialog:'',word:'',rebuild:false,key:'',target:'',idx:0,groups:null,verified:null,scope:1,path:'',min:1,exclude:'',tags:'',
  words:{unlock:'ENABLE',lock:'DISABLE',execute:'EXECUTE',restore:'RESTORE',purge:'DELETE',options:'ENABLE',verify:'COMPARE'},
  states:{queued:'Queued',running:'In progress',done:'Completed',review:'Needs review',interrupted:'Interrupted',stopped:'Stopped'},
  get dirty(){return !!u.o&&(JSON.stringify(u.o)!==JSON.stringify(u.data.options)||u.exclude!==(u.data.options.exclude||[]).join('\n')||u.tags!==(u.data.options.protectedTags||[]).join('\n'))},
  discard(){u.o=JSON.parse(JSON.stringify(u.data.options));u.exclude=u.o.exclude.join('\n');u.tags=u.o.protectedTags.join('\n');u.msg=''},
  get q(){return u.data.quarantine.find(r=>r.id===u.key)||u.data.quarantine[0]},
  get task(){return u.data.task},
  get running(){return ['running','queued'].includes(u.task?.state)},
  get volume(){return u.data.quarantine.reduce((n,r)=>n+r.size,0)},
  get disks(){return boot.value.roots.filter((x,i,a)=>a.findIndex(y=>y.device===x.device)===i)},
  get group(){return u.groups?.[u.idx]},
  ask(op){u.dialog=op;u.word='';u.rebuild=false;u.target=u.q?.id;u.msg=''},
  select(r){u.scope=r.id;u.path=r.path;u.groups=null;u.verified=null;go('duplicates')},
  save(){if(u.o.enabled&&!u.data.options.enabled)u.ask('options');else u.send('options')},
  async send(op='status'){
   if(u.busy||dead)return
   u.busy=true;clearTimeout(timer)
   if(op!=='status')u.msg=''
   try{
    let params:any={operation:op,confirm:u.word}
    if(['lock','unlock'].includes(op)){
     params.operation='options'
     params.options=JSON.stringify({enabled:op==='unlock'})
    }
    if(op==='options'){
     const lines=s=>s.split('\n').map(x=>x.trim()).filter(Boolean)
     params.options=JSON.stringify({...u.o,exclude:lines(u.exclude),protectedTags:lines(u.tags)})
    }
    if(['restore','purge','stop'].includes(op))params.key=op==='stop'?u.task.id:u.target
    if(['verify','candidates'].includes(op)){
     params.job=job.value.id;params.scope=u.scope;params.minbytes=Math.ceil(u.min*1048576)
     if(op==='verify')params.size=u.group.size
     else{u.groups=null;u.idx=0}
     u.verified=null
    }
    const r=await api('operations',params)
    u.dialog='';u.word=''
    if(op==='verify'){u.verified=r.identical;return}
    if(op==='candidates'){u.groups=r.groups;u.path=r.root;return}
    u.data=r
    if(u.o&&['lock','unlock'].includes(op))u.o.enabled=r.options.enabled
    if(!u.o||op==='options'){
     u.o=JSON.parse(JSON.stringify(r.options));u.exclude=(u.o.exclude||[]).join('\n');u.tags=(u.o.protectedTags||[]).join('\n')
     if(!boot.value.roots.some(x=>x.path===u.o.root))u.o.root=boot.value.roots[0]?.path
    }
    u.msg=({options:'Settings saved. Plans must be checked again.',restore:'File restored.',purge:'File permanently deleted.',stop:'Stop requested.'})[op]||''
   }catch(e){if(op==='options'){
      const msg=e.message||''
      if(/warning|alarm|inode|free space|repeat|quiet hours|threshold/i.test(msg))u.section='Notifications'
      else if(/time|schedule|scan type|day of week/i.test(msg))u.section='Schedules'
      else if(/exclusion/i.test(msg))u.section='Exclusions'
      else if(/tag|image/i.test(msg))u.section='Rules'
      else u.section='General'
    }u.msg=e.message||'Cannot confirm status. Refresh before another action.';u.dialog='';u.word=''}
   finally{u.busy=false;if(!dead&&u.running)timer=setTimeout(()=>u.send(),1500)}
  }
 })
 watch(()=>job.value?.id,()=>{u.groups=null;u.verified=null;u.scope=1;u.path=''})
 onUnmounted(()=>{dead=true;clearTimeout(timer)})
 return u
}
