import {reactive,watch} from 'vue'
export function historyTools(api,boot,job,rev,fail,go,tab,site){
 let serial=0
 const h:any=reactive({
  pair:[],query:'',mode:'',filter:'',log:'',onlyErrors:false,image:'',parts:null,loading:false,pending:false,
  get rows(){return boot.value.history.filter(x=>(!h.mode||x.mode===h.mode)&&x.root.toLowerCase().includes(h.query.toLowerCase()))},
  get logs(){return (rev.data?.audit||[]).filter(x=>(!h.onlyErrors||/blocked|error|review|interrupted/i.test(x.status))&&[x.action,x.status,x.actor,...x.paths].join(' ').toLowerCase().includes(h.log.toLowerCase()))},
  get selected(){return h.logs[rev.logIndex]||h.logs[0]},
  get prior(){const j=job.value
   if(!j||j.state!=='done')return null
   const candidates=boot.value.history.filter(x=>x.created<j.created&&x.root===j.root&&x.state==='done'&&x.disk.device===j.disk.device&&JSON.stringify(x.exclusions||[])===JSON.stringify(j.exclusions||[]))
   return candidates.find(x=>x.id===boot.value.baseline)||candidates[0]},
  get changes(){return h.prior?Array.from(new Set([...Object.keys(job.value.categories),...Object.keys(h.prior.categories)])).map((k:string)=>({name:k,old:h.prior.categories[k]||0,new:job.value.categories[k]||0})).sort((a,b)=>(b.new-b.old)-(a.new-a.old)):[]},
  get alarm(){return boot.value.emergency},
  get chosen(){return h.pair.length===2?h.pair:[]},
  async pin(j){
   if(h.pending)return
   h.pending=true
   try{const r=await api('operations',{operation:'baseline',job:j.id===boot.value.baseline?'':j.id})
    boot.value.baseline=r.baseline;h.pair=[]
   }catch(e){fail(e)}finally{h.pending=false}
  },
  compare(){if(!h.pair.length&&h.prior)h.pair=[h.prior.id,job.value.id];go('compare')},
  async inspect(){
   const token=++serial
   h.loading=true
   try{const r=await api('sites',{job:job.value.id,site:site.value.id});if(token===serial)h.parts=r.groups}
   catch(e){if(token===serial)fail(e)}finally{if(token===serial)h.loading=false}
  },
  exportTable(rows,filename){
   if(!window.confirm('Local CSV may include directory names, accounts and operation details. Download with identifiers?'))return
   const csv=rows.map(row=>row.map(x=>{let s=String(x??'');if(typeof x==='string'&&/^[\s]*[=+@-]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"'}).join(';')).join('\r\n')
   const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\ufeff',csv],{type:'text/csv;charset=utf-8'}));a.download='DiskPeek-'+filename+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)
  }
 })
 watch(()=>site.value?.id,()=>{serial++;h.parts=null;h.loading=false})
 watch(()=>job.value?.id,()=>{h.pair=[]})
 watch(()=>job.value?.id,()=>{h.image='';h.log='';h.onlyErrors=false})
 return h
}
