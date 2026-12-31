const fs=require('fs'),{compile}=require('@vue/compiler-dom')
const read=x=>fs.readFileSync(x,'utf8')
const version=JSON.parse(read('diskpeek/info.json')).versions
const inspector=read('src/inspector.html')
let source=compile(read('src/view.html').replace('<!--file-action-->',inspector.replaceAll('subject','detail.item')).replace('<!--diagnostic-action-->',inspector.replaceAll('subject','r')).replaceAll('__DP_VERSION__',version).replace('<!--hero-->',read('src/hero.html')).replace('<!--areas-->',read('src/areas.html')).replace('<!--wizard-->',read('src/wizard.html')),{mode:'module',prefixIdentifiers:true}).code
fs.writeFileSync('src/render.js',source)
const code=require('esbuild').buildSync({entryPoints:['src/app.ts'],write:false,bundle:true,loader:{'.css':'text'},minify:true,define:{'process.env.NODE_ENV':'"production"',__VUE_OPTIONS_API__:'true',__VUE_PROD_DEVTOOLS__:'false',__VUE_PROD_HYDRATION_MISMATCH_DETAILS__:'false'}}).outputFiles[0].text
fs.writeFileSync('diskpeek/index.html','<div id="diskpeek02" style="width:min(1140px,94vw);max-width:100%;display:block">DiskPeek · Loading…</div>\n<script>\n(()=>{const __DP_VERSION__='+JSON.stringify(version)+';\n'+code.replace(/<\/script/gi,'<\\/script')+'\n})();\n</script>')
fs.writeFileSync('diskpeek/LICENSES.txt',['vue','lucide-vue-next'].map(x=>read('node_modules/'+x+'/LICENSE')).join('\n'))
