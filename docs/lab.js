'use strict';
const $=id=>document.getElementById(id);
const lamps='ABCDEFGH', keys='01234567';
const bits=Array.from({length:256},(_,v)=>Array.from({length:8},(_,j)=>j).filter(j=>v>>j&1));
const masks=bits.map((_,i)=>i), pool=n=>masks.filter(v=>bits[v].length===n);
const permutations=[];
function enumerate(a,left){
  if(!left.length){permutations.push(a);return;}
  for(const k of left)enumerate([...a,k],left.filter(x=>x!==k));
}
enumerate([],bits[255]);
const signal=(w,a)=>w.reduce((y,k,j)=>y|((a>>k&1)<<j),0);
const chord=(w,g)=>bits[g].reduce((c,j)=>c|1<<w[j],0);
const random=xs=>xs[Math.floor(Math.random()*xs.length)];
let zh=navigator.language.startsWith('zh'),goal,wiring,selected,log,spent,done,errors,answers,estimate,posterior;
const tr=(a,b)=>zh?b:a;
const name=(v,s=keys)=>bits[v].map(k=>s[k]).join(' ');
const labels=[...document.querySelectorAll('[data-zh]')];
labels.forEach(el=>el.dataset.en=el.innerHTML);
function language(){
  document.documentElement.lang=zh?'zh':'en';
  labels.forEach(el=>el.innerHTML=zh?el.dataset.zh:el.dataset.en);
  $('lang').textContent=zh?'EN':'中文';
  const names={astra:tr('Astra program','Astra 自编程序'),spreadentropy:tr('Spread, entropy','Spread，熵评分'),spread:tr('Spread, goal pairs','Spread，目标评分'),spreadmap:tr('Spread, all pairs','Spread，完整接线'),focus:'Focus',sparse:tr('Fixed sparse code','固定稀疏编码')};
  $('chart').innerHTML='<div class="charthead"><span>■ '+tr('Wiring recovery','完整接线识别率')+'</span><b>● '+tr('Success (95% CI)','成功率（95% 区间）')+'</b></div>'+
  Object.entries(names).map(([k,title])=>{
    const [m,s,l,h]=data[k];
    return '<div class="series"><span>'+title+'</span><div class="track" title="'+m+'% / '+s+'%"><div style="left:'+((m-50)*2.5)+'%;width:'+((s-m)*2.5)+'%"></div></div><span>'+s.toFixed(1)+'% ('+l.toFixed(1)+'–'+h.toFixed(1)+')</span></div>';
  }).join('')+'<div class="series"><span></span><div class="scale"><span>50%</span><span>60%</span><span>70%</span><span>80%</span><span>90%</span></div></div>';
  draw();
}
function decode(){
  const acc=new Float64Array(256), min=Math.min(...errors);
  const odds=$('noise').checked?.03/.97:0;
  let total=0;
  for(let i=0;i<errors.length;i++){
    const p=odds**(errors[i]-min);
    total+=p;acc[answers[i]]+=p;
  }
  const best=Math.max(...acc);
  estimate=acc.findIndex(p=>p>=best-1e-14*total);
  posterior=best/total;
}
function reset(){
  goal=random(pool(random([2,3,4])));wiring=random(permutations);
  log=[];selected=0;spent=0;done=false;
  errors=new Uint8Array(permutations.length);
  answers=Uint8Array.from(permutations,w=>chord(w,goal));
  decode();draw();
}
function probe(a){
  if(done||!a||log.length>=5||spent+bits[a].length>14)return;
  const noise=$('noise').checked;
  let seen=0,on=0,y='';
  const x=signal(wiring,a);
  for(let j=0;j<8;j++){
    if(noise&&Math.random()<.35){y+='?';continue;}
    let b=(x>>j&1)^(noise&&Math.random()<.03);
    on|=b<<j;seen|=1<<j;y+=String(b);
  }
  for(let i=0;i<errors.length;i++)errors[i]+=bits[(signal(permutations[i],a)^on)&seen].length;
  log.push({a,y});spent+=bits[a].length;selected=0;decode();draw();
}
// Expectation of r^max(S-gap,0) under the less likely state.
function table(){
  const f=$('noise').checked?.03:0,e=$('noise').checked?.35:0;
  let p=[1],out=[];
  for(let d=0;d<=8;d++){
    out.push(Array.from({length:9},(_,gap)=>p.reduce((v,q,k)=>v+q*(f/(1-f))**Math.max(d-k-gap,0),0)));
    const next=Array(p.length+2).fill(0);
    p.forEach((v,k)=>{next[k]+=v*(1-e)*(1-f);next[k+1]+=v*e;next[k+2]+=v*(1-e)*f;});
    p=next;
  }
  return out;
}
function policy(){
  const t=log.length,remaining=14-spent;
  if(t<2&&remaining>=3)return [7,25][t];
  const k=Math.min(4,remaining,Math.max(1,Math.ceil(remaining/(5-t))));
  const ids=permutations.map((_,i)=>i).sort((a,b)=>errors[a]-errors[b]||a-b).slice(0,64);
  const overlap=table(),r=$('noise').checked?.03/.97:0;
  let costs=pool(k).map(a=>{
    const z=ids.map(i=>signal(permutations[i],a));let cost=0;
    for(let j=1;j<ids.length;j++){
      const b=ids[j],w=r**(errors[b]-errors[ids[0]]);
      for(let i=0;i<j;i++){
        const c=ids[i];if(answers[c]===answers[b])continue;
        cost+=w*overlap[bits[z[i]^z[j]].length][Math.min(8,errors[b]-errors[c])];
      }
    }
    return {a,cost};
  });
  const v=costs.map(x=>x.cost);
  return costs.find(x=>x.cost<=Math.min(...v)+1e-12*Math.max(1,...v)).a;
}
function draw(){
  $('budget').textContent=tr('Probes ','浅按轮数 ')+log.length+'/5    ·    '+tr('Touches ','单指次数 ')+spent+'/14';
  $('target').innerHTML=[...lamps].map((s,j)=>'<span class="'+(goal>>j&1?'on':'')+'">'+s+'</span>').join('');
  $('target').setAttribute('aria-label',tr('Target ','目标 ')+name(goal,lamps));
  const canProbe=!done&&log.length<5&&spent<14;
  $('noise').disabled=log.length>0||done;
  for(let i=0;i<8;i++){
    const btn=$('key'+i);btn.className=selected>>i&1?'selected':'';
    btn.setAttribute('aria-pressed',String(!!btn.className));
    btn.disabled=done||(!(selected>>i&1)&&bits[selected].length>=4);
  }
  $('auto').disabled=!canProbe;
  $('play').disabled=!canProbe||!selected||bits[selected].length+spent>14;
  $('commit').disabled=done||bits[selected].length!==bits[goal].length;
  $('select').disabled=done||!log.length;
  $('history').innerHTML='<div class="logrow"><span>'+tr('Keys','键号')+'</span>'+[...lamps].map(c=>'<span>'+c+'</span>').join('')+'</div>'+
    Array.from({length:5},(_,i)=>{
      const row=log[i];return '<div class="logrow"><span>'+(row?name(row.a):'·')+'</span>'+[...(row?row.y:'........')].map(c=>'<span class="'+({'0':'zero','1':'one','?':'missing','.':'empty'}[c])+'">'+(c==='.'?'&nbsp;':c)+'</span>').join('')+'</div>';
    }).join('');
  if(done){
    const outcome=signal(wiring,selected);
    $('message').textContent=(outcome===goal?tr('Match. ','成功。'):tr('Miss. ','未命中。'))+tr('Lit lamps ','实际亮灯 ')+name(outcome,lamps)+tr('   /   Correct keys ','   /   正确按键 ')+name(chord(wiring,goal));
    $('hint').textContent=tr('Actual wiring, lamp → key     ','实际接线，灯 → 键     ')+wiring.map((k,j)=>lamps[j]+k).join(' · ');
  }else{
    $('message').textContent=tr('Commit with exactly ','最终深按 ')+bits[goal].length+tr(' keys. ',' 个键。')+(canProbe?'':tr('Probing is over.','浅按已结束。'));
    $('hint').textContent=log.length?tr('Suggested chord   ','建议组合   ')+name(estimate)+tr('    /    Posterior   ','    /    后验概率   ')+(posterior*100).toFixed(1)+'%':tr('Probe once to get a suggestion.','浅按一次后查看组合建议。');
  }
}
for(let i=0;i<8;i++){
  const btn=document.createElement('button');btn.id='key'+i;btn.textContent=i;
  btn.onclick=()=>{selected^=1<<i;draw();};$('keys').append(btn);
}
$('reset').onclick=reset;$('play').onclick=()=>probe(selected);
$('noise').onchange=()=>{decode();draw();};
$('auto').onclick=()=>probe(policy());
$('commit').onclick=()=>{done=true;draw();};
$('select').onclick=()=>{selected=estimate;draw();};
$('lang').onclick=()=>{zh=!zh;language();};
reset();language();
