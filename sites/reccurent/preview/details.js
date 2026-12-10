const members=document.querySelector('#members')
const price=document.querySelector('#price')
const total=document.querySelector('[data-revenue]')
const meter=document.querySelector('.meter')
const fmt=new Intl.NumberFormat('ru-RU')
function update(){
 for(const input of [members,price]){
  const box=input.closest('.setting')
  const value=Number(input.value)
  const label=fmt.format(value)+(input===price?' ₽':'')
  box.querySelector('output').textContent=label
  input.setAttribute('aria-valuetext',label)
  input.style.setProperty('--progress',100*(value-input.min)/(input.max-input.min)+'%')
  box.querySelector('[data-step="-1"]').disabled=value<=Number(input.min)
  box.querySelector('[data-step="1"]').disabled=value>=Number(input.max)
 }
 const revenue=Number(members.value)*Number(price.value)
 total.textContent=fmt.format(revenue)+' ₽'
 const filled=meter.children.length*revenue/(members.max*price.max)
 Array.from(meter.children).forEach((bar,i)=>bar.style.setProperty('--level',Math.min(1,Math.max(0,filled-i))*100+'%'))
}
for(const input of [members,price]){
 input.addEventListener('input',update)
 for(const button of input.closest('.setting').querySelectorAll('button')){
  button.addEventListener('click',()=>{
   input.stepUp(Number(button.dataset.step))
   update()
  })
 }
}
window.addEventListener('pageshow',update)
update()
