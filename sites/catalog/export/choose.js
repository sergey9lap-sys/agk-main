const panel=document.querySelector('#picker');
const paths=[
 ['Работать с людьми и командами','В каком формате хотите работать?',[
  ['Проводить сессии, на которых команда принимает решения','moderator','Вы освоите проведение стратегических сессий и сможете помогать командам договариваться о следующих шагах.'],
  ['Сопровождать клиента от цели до результата','mentoring','Вы разберёте путь от выбора клиента до подведения итогов и получите 37 инструментов для работы.']]],
 ['Развивать свой продукт и личный бренд','Что сейчас важнее?',[
  ['Собрать знания в курс или линейку продуктов','metodologiya','Программа поможет выстроить структуру курса и связать несколько продуктов в единую линейку.'],
  ['Определить свою нишу и понять, что предлагать','archetype','Распаковка поможет выбрать позиционирование и понять, какие продукты подходят именно вам.']]],
 ['Расти вместе с другими экспертами','Чего вам сейчас больше всего не хватает?',[
  ['Сообщества и разборов лидеров рынка','method-club','В клубе можно изучать стратегии других экспертов и развиваться в профессиональном сообществе.'],
  ['Практики ведения групповых обсуждений','moderator','Программа поможет научиться вести обсуждение и приводить команду к общему решению.'],
  ['Метода для индивидуальной работы с клиентом','mentoring','Программа поможет выстроить практику сопровождения клиентов и освоить инструменты ментора.']]]
];
function add(tag,text,parent=panel,cls=''){
 const el=document.createElement(tag);el.textContent=text;el.className=cls;parent.append(el);return el;
}
function show(i=null,j=null,focus=true){
 panel.replaceChildren();
 const result=j!==null,first=i===null;
 add('small',result?'Вам может подойти':first?'Вопрос 1 из 2':'Вопрос 2 из 2');
 let title;
 if(result){
  const [,id,reason]=paths[i][2][j],section=document.getElementById(id);
  title=add('h3',section.querySelector('h2').textContent);
  add('p',reason);
  add('a','Открыть программу',panel,'cta').href=section.querySelector('.cta').getAttribute('href');
 }else{
  title=add('h3',first?'Какую задачу хотите решить?':paths[i][1]);
  const group=add('div','',panel,'answers');
  (first?paths:paths[i][2]).forEach(([label],n)=>add('button',label,group).onclick=()=>first?show(n):show(i,n));
 }
 if(!first)add('button',result?'Подобрать заново':'Назад',panel,'back').onclick=()=>show();
 title.tabIndex=-1;
 if(focus){title.focus({preventScroll:true});panel.scrollIntoView({block:'nearest'});}
}
show(null,null,false);

