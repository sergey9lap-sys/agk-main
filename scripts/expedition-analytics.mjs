import {withPremiumConsent} from './premium-surfaces.mjs';
import {withAnalytics} from './analytics.mjs';
export function expedition(html,edition,thanks=false){
 const id=edition==='com'?110484887:110484880;
 const page=withAnalytics(withPremiumConsent(html,edition,{slug:'expedition',webinar:true}),edition,{consentCookie:'agk_cookie_consent_expedition'});
 const event=thanks?'CompleteRegistration':'ExpeditionFormOpen';
 return page.replace('</body>',`<style>body .premium-cookie{background:#10352d;color:#fff4dc;box-sizing:border-box;font:15px/1.4 system-ui}body .premium-cookie button{border-color:#ffb347;color:#fff4dc}body .premium-cookie [data-premium-accept]{background:#ffb347;color:#291b0c}body .premium-cookie-settings{margin:10px auto;color:inherit}</style>
<script>(() => {
 const key='expedition-form-030127';
 function send(){
 if(!document.cookie.split('; ').includes('agk_cookie_consent_expedition=accepted'))return;
 try{
 if(${thanks}){
 const time=Number(sessionStorage.getItem(key));
 if(!time||Date.now()-time>7200000)return;
 sessionStorage.removeItem(key);
 }else sessionStorage.setItem(key,String(Date.now()));
 }catch{if(${thanks})return}
 window.ym?.(${id},'reachGoal','${thanks?'expedition_thanks':'expedition_form_open'}');
 ${edition==='com'?"window.fbq?.('"+(thanks?'track':'trackCustom')+"','"+event+"');":''}
 }
 const modal=document.querySelector('#signup');
 if(modal)new MutationObserver(()=>{if(modal.open)send()}).observe(modal,{attributes:true,attributeFilter:['open']});
 else if(${thanks})send();
})();</script></body>`);
}
