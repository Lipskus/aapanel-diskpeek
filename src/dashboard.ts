export const metadata:any={
 'Temporary':['FileClock','#a984d6','Review temporary data','Installations and downloads'],
 'Trash':['Archive','#c47955','Review trash','Restorable data'],
 'Crash dumps':['Info','#eb6271','Review dumps','Crash diagnostics'],
 'Web server':['Globe','#219fa0','Review web server','Cache and installations'],
 'PHP':['File','#9775d6','Review PHP','Versions and sources'],
 'Python':['Package','#448bcd','Review Python','pip cache and bytecode'],
 'Node.js':['Layers','#68a340','Review Node.js','npm, Yarn and pnpm'],
 'Composer':['Package','#bf8c51','Review Composer','Cache'],
 'Containers':['Container','#05ad70','Review container data','Layers and runtime data'],
 'System':['Monitor','#388af5','Review system files','Installations and libraries'],
 'Websites':['Globe','#00b9a2','Review site files','Media and large assets'],
 'Database software':['Database','#9266d7','Review database software','Installation and libraries'],
 'Databases':['Database','#9661eb','Review database sizes','Protected data files'],
 'aaPanel':['PanelsTopLeft','#e69a0b','Review monitoring history','Panel database and runtime'],
 'Logs':['ScrollText','#e46f40','Review log rotation','Size and modification time'],
 'Backups':['Archive','#198ed2','Review backups','Compare dates and sizes'],
 'Other':['Ellipsis','#8293ac','Identify large files','No assigned service']
}
export function splitMap(entries:any[],compact=false){
 const items=entries.filter(x=>x[1]>0),out:any[]=[]
 // Keep area proportional. Only combine categories in the overview.
 if(compact&&items.length>5){
  const tail=items.splice(4)
  items.push(['__more',tail.reduce((n,r)=>n+r[1],0)])
 }
 function layout(a:any[],x:number,y:number,w:number,h:number){
  if(!a.length)return
  if(a.length===1){out.push({label:a[0][0],value:a[0][1],x,y,w,h});return}
  let total=a.reduce((s,v)=>s+v[1],0),v=a[0][1],i=1
  while(i<a.length-1 && Math.abs(total/2-v-a[i][1])<Math.abs(total/2-v)){v+=a[i][1];i++}
  const t=v/total
  if(w*2>=h){layout(a.slice(0,i),x,y,w*t,h);layout(a.slice(i),x+w*t,y,w*(1-t),h)}
  else{layout(a.slice(0,i),x,y,w,h*t);layout(a.slice(i),x,y+h*t,w,h*(1-t))}
 }
 const sum=(arr:any[])=>arr.reduce((s,x)=>s+x[1],0)
 if(items.length>=5 && sum(items.slice(3))>sum(items)*.27 && items[items.length-1][1]>sum(items)*.022){
  const first=items.slice(0,3),second=items.slice(3),cut=sum(first)*100/sum(items)
  for(const [row,y,h] of [[first,0,cut],[second,cut,100-cut]] as any[]){
   let x=0
   for(const [label,value] of row){
    const w=value*100/sum(row)
    out.push({label,value,x,y,w,h});x+=w
   }
  }
 }else layout(items,0,0,100,100)
 return out
}
export function trend(rows:any[],job:any,days:number){
 const d=job?.disk
 if(!d)return []
 const end=job.created
 const samples=rows.filter(r=>r.device&&r.device===d.device&&r.total===d.total&&r.ts<end&&r.ts>=end-days*86400)
 samples.push({ts:end,used:d.used})
 const vals=samples.map(r=>r.used),lo=Math.min(...vals),hi=Math.max(...vals)
 return samples.map((r,i)=>({...r,x:6+408*(r.ts-samples[0].ts)/Math.max(end-samples[0].ts,.001),y:hi===lo?62:106-87*(r.used-lo)/(hi-lo)}))
}
