import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const script=readFileSync(new URL('../sites/fest-com-static/method-fest/metric-client.js',import.meta.url),'utf8');
for(const [counter,consent,wrapper] of [['110484887','agk_cookie_consent_method-fest',''],['110484880','agk_cookie_consent',''],['110484880','agk_cookie_consent_web121126','1']]){
  test(consent+' only answers attached GetCourse forms with consent',()=>{
    const events={},calls=[],sent=[];
    const origin='https://agkedu.getcourse.ru';
    const source={postMessage:(m,o)=>sent.push([m.type,m.clientId,o])};
    const addEventListener=(name,fn)=>events[name]=fn;
    const document={currentScript:{dataset:{counter,consent,wrapper}},cookie:consent+'=rejected',addEventListener,querySelectorAll:()=>[{contentWindow:source}]};
    const location={origin:'https://example.org'};
    const parent={document,location,addEventListener,ym:(...args)=>calls.push(args)};
    const window=wrapper?{addEventListener}:parent;
    vm.runInNewContext(script,{window,parent,document,location,setTimeout:f=>f()});
    const request={origin,source,data:{type:'azvdnv:request-client-id'}};
    events.message(request);
    assert.equal(calls.length,0);
    document.cookie=consent+'=accepted';
    events['agk:cookie-consent']();
    assert.deepEqual(calls[0].slice(0,2),[Number(counter),'getClientID']);
    calls[0][2]('1234567890123456789');
    assert.deepEqual(sent,[['azvdnv:client-id','1234567890123456789',origin]]);
    events.message({...request,origin:'https://example.org'});
    events.message({...request,source:{}});
    document.cookie=consent+'=rejected';
    events.message(request);
    assert.equal(sent.length,1);
  });
}
