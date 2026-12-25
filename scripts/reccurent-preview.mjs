import {readFile,writeFile,mkdir} from 'node:fs/promises'
import {resolve} from 'node:path'
export async function connectPreview(root){
 const preview=resolve(root,'reccurent-preview')
 const source=resolve(root,'reccurent')
 const folder=resolve(preview,'spasibo')
 const form=await readFile(resolve(preview,'index.html'),'utf8')
 const success=await readFile(resolve(source,'thanks/index.html'),'utf8')
 const script='/reccurent/assets/main-DpWqQ6GL.js'
 const js=await readFile(resolve(root,script.slice(1)),'utf8')
 const old='window.location.replace("/reccurent/thanks/")'
 if(!js.includes(old)||!form.includes(script)||!form.includes('1631363')||!success.includes('935701723')||!success.includes('href="/reccurent/"')||!success.includes('110484880')||success.includes('fbevents.js'))throw Error('Check RU preview sources')
 await mkdir(folder,{recursive:true})
 await writeFile(resolve(folder,'index.html'),success.replace('href="/reccurent/"','href="/reccurent-preview/"'))
 await writeFile(resolve(preview,'registration25.js'),js.replace(old,'window.location.replace("/reccurent-preview/spasibo/")'))
 await writeFile(resolve(preview,'index.html'),form.replace(script,'/reccurent-preview/registration25.js'))
}
