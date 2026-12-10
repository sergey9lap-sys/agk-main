const slider=document.querySelector('[data-range]')
const bars=[...document.querySelectorAll('.meter i')]
const total=document.querySelector('[data-revenue]')
const reduced=matchMedia('(prefers-reduced-motion: reduce)')
let frame,last=Number(slider.value),displayed=last
function paint(){
 const n=Number(slider.value)
 bars.forEach((bar,i)=>bar.classList.toggle('lit',i<Math.round(n/Number(slider.max)*bars.length)))
 slider.setAttribute('aria-valuetext',n+' участников, '+(n*2900).toLocaleString('ru-RU')+' рублей в месяц')
 if(n===last)return
 last=n
 cancelAnimationFrame(frame)
 const start=performance.now(),from=displayed
 function draw(now){
  const t=reduced.matches?1:Math.min(1,Math.max(0,(now-start)/280))
  displayed=from+(n-from)*(1-(1-t)**3)
  total.textContent=(Math.round(displayed)*2900).toLocaleString('ru-RU')+' ₽'
  if(t<1)frame=requestAnimationFrame(draw)
 }
 frame=requestAnimationFrame(draw)
}
slider.addEventListener('input',paint)
paint()
