import {ref} from 'vue'

export function panelWindow(root:HTMLElement){
 const stored=(key:string)=>{try{return localStorage.getItem('diskpeek.ui.'+key)}catch{return null}}
 const save=(key:string,v:string)=>{try{localStorage.setItem('diskpeek.ui.'+key,v)}catch{}}
 const maximized=ref(stored('max')==='1'),attached=ref(false)
 const dark=ref(false)
 let host=window,anchor=root
 try{
  if(window.frameElement && window.parent.document && !root.closest('.layui-layer,.el-dialog,.bt-dialog,.layui-layer-page,.layer-photos,.modal-content')){
    host=window.parent;anchor=window.frameElement as HTMLElement
  }
 }catch{}
 const doc=host.document
 function theme(){
   const attrs=[doc.documentElement,doc.body].map(e=>[e.className,e.getAttribute('data-theme'),e.getAttribute('theme'),e.getAttribute('data-color-mode'),e.getAttribute('data-mode')].join(' ')).join(' ')
   const bg=host.getComputedStyle(doc.body).backgroundColor
   const rgb=bg.match(/[\d.]+/g)?.map(Number)
   const fallback=rgb && rgb.length>=3 && rgb[3]!==0 ? .299*rgb[0]+.587*rgb[1]+.114*rgb[2]<125 : false
   dark.value=(/\bdark\b|\bblack\b/i.test(attrs)?true:/\blight\b/i.test(attrs)?false:fallback)
 }
 const themeObserver=new MutationObserver(theme)
 for(const el of [doc.documentElement,doc.body])themeObserver.observe(el,{attributes:true,attributeFilter:['class','data-theme','theme','data-mode','data-color-mode','style']})
 theme()
 let dialog:HTMLElement|null=null,closeBtn:HTMLElement|null=null
 const previous=new Map<HTMLElement,Map<string,[string,string]>>()
 function set(el:HTMLElement,k:string,v:string){
   if(!previous.has(el))previous.set(el,new Map())
   const keys=previous.get(el)!
   if(!keys.has(k))keys.set(k,[el.style.getPropertyValue(k),el.style.getPropertyPriority(k)])
   if(el.style.getPropertyValue(k)!==v||el.style.getPropertyPriority(k)!=='important')el.style.setProperty(k,v,'important')
 }
 function apply(el:HTMLElement,values:Record<string,string>){for(const [k,v] of Object.entries(values))set(el,k,v)}
 let w=Number(stored('width'))||1400,h=Number(stored('height'))||0
 function layout(){
   if(!dialog)return
   const W=host.innerWidth,H=host.innerHeight,full=maximized.value
   const width=full?W:Math.min(Math.max(540,w),Math.round(W*(W<760?.98:.95)))
   const height=full?H:Math.min(Math.max(360,h||Math.round(.9*H)),Math.round(H*.9))
   apply(dialog,{position:'fixed',width:width+'px',height:height+'px',left:Math.floor((W-width)/2)+'px',top:Math.floor((H-height)/2)+'px',right:'auto',bottom:'auto',margin:'0px',padding:'0px','max-width':'none','max-height':'none','min-width':'0px','min-height':'0px',transform:'none','box-sizing':'border-box',overflow:'hidden','border-radius':full?'0px':'12px',border:'0px'})
 }
 let resizeCleanup=()=>{}
 function resize(e:PointerEvent){
   if(!dialog||maximized.value)return
   e.preventDefault()
   const handle=e.currentTarget as HTMLElement
   handle.setPointerCapture(e.pointerId)
   const x=e.screenX,y=e.screenY,start=dialog.getBoundingClientRect()
   const move=(ev:PointerEvent)=>{
     w=Math.min(host.innerWidth*.95,Math.max(540,start.width+2*(ev.screenX-x)))
     h=Math.min(host.innerHeight*.90,Math.max(360,start.height+2*(ev.screenY-y)))
     layout()
   }
   const end=()=>{save('width',String(w));save('height',String(h));resizeCleanup()}
   resizeCleanup=()=>{handle.removeEventListener('pointermove',move);handle.removeEventListener('lostpointercapture',end)}
   handle.addEventListener('pointermove',move);handle.addEventListener('lostpointercapture',end)
 }
 function attach(){
  if(!root.isConnected||dialog)return
  const candidate=anchor.closest<HTMLElement>('.layui-layer,.layui-layer-page,.layui-layer-iframe,.bt-dialog,.el-dialog,.modal-content,[role="dialog"]')
  if(!candidate||candidate===doc.body)return
  const head=candidate.querySelector<HTMLElement>('.layui-layer-title,.bt-dialog-header,.el-dialog__header,.modal-header,[class*="dialog-title"]')
  const btn=candidate.querySelector<HTMLElement>('.layui-layer-close,.el-dialog__headerbtn,.bt-dialog-close,.modal-header .close,[aria-label="Close"],[aria-label="Close"]')
  if(!head||!btn||head.contains(anchor)||btn.contains(anchor)||!(/diskpeek/i.test(head.textContent||'')||head.querySelector('img[src*="diskpeek"]')))return
  dialog=candidate;closeBtn=btn
  set(head,'display','none')
  set(btn.closest<HTMLElement>('.layui-layer-setwin')||btn,'display','none')
  const nativeGrip=candidate.querySelector<HTMLElement>('.layui-layer-resize')
  if(nativeGrip)set(nativeGrip,'display','none')
  function fill(node:HTMLElement){apply(node,{width:'100%',height:'100%','max-height':'none','max-width':'none','min-width':'0px','min-height':'0px',padding:'0px',margin:'0px',overflow:'hidden','box-sizing':'border-box',display:'block',border:'0px'})}
  for(let n:HTMLElement|null=anchor;n&&n!==dialog;n=n.parentElement)fill(n)
  if(anchor!==root)for(let n:HTMLElement|null=root;n;n=n.parentElement)fill(n)
  attached.value=true;layout();host.addEventListener('resize',layout)
 }
 function close(){if(closeBtn?.isConnected)closeBtn.click()}
 function expand(){
   if(!dialog){if(document.fullscreenElement)document.exitFullscreen();else root.requestFullscreen?.().catch(()=>{});return}
   maximized.value=!maximized.value;save('max',maximized.value?'1':'0');layout()
 }
 const timers=[0,80,350,900,1800].map(t=>window.setTimeout(()=>{attach();layout()},t))
 function cleanup(){
   timers.forEach(t=>clearTimeout(t));themeObserver.disconnect()
   host.removeEventListener('resize',layout);resizeCleanup()
   for(const [el,keys] of previous)for(const [key,[val,priority]] of keys)el.style.setProperty(key,val,priority)
   previous.clear()
 }
 return {attached,maximized,dark,close,expand,resize,cleanup}
}
