// Май 2027. После согласования добавить только новые адреса регистрации/оплаты.
const checkout = { basic: '', standard: '', premium: '' };
const $ = selector => document.querySelector(selector);
const menu = $('.menu'), links = $('#links'), modal = $('dialog');
const contact = $('.contacts a').href;
function toggleMenu(open) {
  menu.setAttribute('aria-expanded', String(open));
  links.classList.toggle('open',open);
}
menu.addEventListener('click',()=>toggleMenu(!links.classList.contains('open')));
document.addEventListener('click',e=>{if(!menu.contains(e.target))toggleMenu(false)});
document.addEventListener('keydown',e=>{
  if(e.key==='Escape' && links.classList.contains('open')){toggleMenu(false);menu.focus()}
});
$('.alternative').href=$('.contacts a:last-child').href;
$('.close').addEventListener('click',()=>modal.close());
modal.addEventListener('click',e=>{
  const r=modal.getBoundingClientRect();
  if(e.target===modal && (e.clientX<r.left || e.clientX>r.right || e.clientY<r.top || e.clientY>r.bottom))modal.close();
});
for(const card of document.querySelectorAll('[data-plan]')){
  const key=card.dataset.plan, btn=card.querySelector('a'), name=card.querySelector('h3').textContent;
  const price=card.querySelector('.price strong').textContent;
  const free=key==='basic', verb=free?'получить бесплатный билет для очного участия':'купить билет';
  btn.setAttribute('aria-label',btn.textContent+' — '+name);
  if(checkout[key]){btn.href=checkout[key]; continue}
  const draft='Здравствуйте! Хочу '+verb+' на МЕТОД:ФЕСТ в мае 2027 года — тариф «'+name+'», '+price;
  btn.href=contact+'?text='+encodeURIComponent(draft);
  if(typeof modal.showModal!=='function')continue;
  btn.addEventListener('click',e=>{
    if(e.ctrlKey || e.metaKey || e.altKey || e.shiftKey)return;
    e.preventDefault();
    $('#ticketTitle').textContent=name+' — '+price;
    $('.next').textContent=free?'Билет даёт право на очное участие без доступа к записям конференции — для оформления напишите организаторам в Telegram':'Напишите организаторам в Telegram, чтобы уточнить условия и получить ссылку на оплату — тариф уже указан в сообщении';
    $('.message').href=btn.href;
    modal.showModal();
  });
}
const sticky=$('.sticky');
const hero=$('.hero'), section=$('#tickets'), final=$('.final');
function checkPosition(){
 const bottom=window.innerHeight;
 sticky.hidden=hero.getBoundingClientRect().bottom>0 || section.getBoundingClientRect().top<bottom && section.getBoundingClientRect().bottom>0 || final.getBoundingClientRect().top<bottom;
}
window.addEventListener('scroll',checkPosition,{passive:true});
window.addEventListener('resize',checkPosition);
checkPosition();
