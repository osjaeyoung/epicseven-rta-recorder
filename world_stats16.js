'use strict';
const $=s=>document.querySelector(s), $all=s=>[...document.querySelectorAll(s)], DB=JSON.parse($('#pool').textContent), H=DB.heroes, all=visibleMatches(DB.matches);
function visibleMatches(rows){
 return rows.filter(r=>r.s!=='cap').map((r,i)=>({...r,n:i+1}))
}
const icon=k=>'<svg class="ic" aria-hidden="true"><use href="#'+k+'"/></svg>',esc=v=>String(v??'').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x])), label=c=>H[c]?.name||'미확인', sn=c=>H[c]?.short||'미확인';
const srcname={all:'전체',auto:'자동 기록',log:'밴픽 도우미'},roles={warrior:'전사',mage:'마도사',manauser:'정령사',assassin:'도적',ranger:'사수',knight:'기사'},elms={ice:'냉기',fire:'화염',wind:'자연',dark:'암속성',light:'광속성',aether:'에테르'};
const nfmt=n=>n==null?'—':n.toLocaleString('ko-KR'), won=a=>a.reduce((s,r)=>s+Number(r.win),0),pct=(x,n)=>n?(x*100/n).toFixed(1)+'%':'—',wr=a=>pct(won(a),a.length),wl=a=>a.length?won(a)+'승 '+(a.length-won(a))+'패':'—',rate=a=>a.length?won(a)/a.length:-1;
const order=r=>r.first===null?'미확인':r.first?'선픽':'후픽', stamp=r=>r.t?r.t.slice(5,16).replace('-','/'):'#'+r.id,vs='<span class="vs">VS</span>',gap='<div class="gap"></div>', empty=(txt='선택한 조건에 해당하는 기록이 없습니다.')=>'<div class="empty">'+esc(txt)+'</div>';
const btn=(k,v,title,cls='')=>'<button type="button" data-'+k+'="'+esc(v)+'" class="'+cls+'">'+title+'</button>',panel=(s,c='')=>'<section class="panel '+c+'">'+s+'</section>',head=(title,other='',cl='')=>'<div class="head '+cl+'"><h2>'+title+'</h2>'+other+'</div>',note=t=>'<div class="note">'+t+'</div>',more=(k,t='전체 보기')=>btn('tab',k,t+icon('arrow'),'link');
const opt=(v,l,cur)=>'<option value="'+esc(v)+'"'+(String(v)===String(cur)?' selected':'')+'>'+esc(l)+'</option>',sel=(id,obj,cur,title)=>'<select aria-label="'+title+'" id="'+id+'">'+Object.entries(obj).map(([k,t])=>opt(k,t,cur)).join('')+'</select>',tabs=(key,obj,cur)=>'<div class="tabs">'+Object.entries(obj).map(([k,t])=>btn(key,k,t,k===cur?'on':'')).join('')+'</div>';
const search=(id,value,p='영웅 이름 · 별명 검색')=>'<label class="search">'+icon('search')+'<input aria-label="'+p+'" type="search" id="'+id+'" placeholder="'+p+'" value="'+esc(value)+'" autocomplete="off"></label>';
const normalize=t=>String(t).replace(/\s+/g,'').toLowerCase(), hit=(c,q)=>c&&[label(c),sn(c),...H[c].alias].some(n=>normalize(n).includes(normalize(q))), cssrate=a=>rate(a)<0?'':rate(a)>=.5?'win':'loss';
function ratebar(a,bar=true){return '<span class="rateinline">'+(bar&&a.length?'<span class="bar"><i style="width:'+wr(a)+'"></i></span>':'')+'<span class="pct '+cssrate(a)+'">'+wr(a)+'</span></span>'}
function pic(c,size=38,bo='',hint=''){
 return '<span title="'+esc(label(c)+hint)+'" class="portrait '+bo+'" style="--size:'+size+'px">'+(c?'<img src="'+H[c].src+'" alt="'+esc(label(c))+'">':'?')+(bo==='prot'?icon('shield'):'')+'</span>'
}
function hero(c,s='L',des='',size=38,short=false){
 const txt=short?'<span class="official">'+esc(label(c))+'</span><span class="shortened">'+esc(sn(c))+'</span>':esc(label(c));
 const html=pic(c,size)+'<span>'+txt+(des?'<small>'+esc(des)+'</small>':'')+'</span>';
 return c?btn('hero',s+c,html,'hero'):'<span class="hero">'+html+'</span>'
}
const mini=(c,s)=>btn('hero',s+c,pic(c,32)), team=(r,k,size)=>'<span class="portraits">'+r[k].map((c,i)=>pic(c,size,r[k==='L'?'i':'j']===i?'banned':i===2?'prot':'',' · '+(i+1)+'픽'+(r[k==='L'?'i':'j']===i?' 밴':i===2?' 보호':''))).join('')+'</span>';
const sortFreq=(a,b)=>b.length-a.length, asGroups=(a,fn)=>{let m=new Map; for(let r of a)for(const k of new Set(fn(r).filter(Boolean))){if(!m.has(k))m.set(k,[]);m.get(k).push(r)}return [...m].sort((a,b)=>sortFreq(a[1],b[1]))};
function combos(a,n){if(n===0)return [[]];return a.flatMap((x,i)=>combos(a.slice(i+1),n-1).map(t=>[x,...t]))}

const profileKey='epicseven-rta-recorder.profile';
function checkProfile(raw){
 const name=typeof raw?.name==='string'?raw.name.trim().slice(0,22):'';
 const hero=typeof raw?.hero==='string'&&Object.hasOwn(H,raw.hero)?raw.hero:'';
 return {name,hero}
}
function loadProfile(){
 try{return checkProfile(JSON.parse(localStorage.getItem(profileKey)))}
 catch{return checkProfile(null)}
}
let profile=loadProfile();
function renderProfile(){
 $('#nickname').textContent=profile.name||'내 전적';
 $('#avatar').hidden=!profile.hero;
 $('#defaultAvatar').toggleAttribute('hidden',Boolean(profile.hero));
 if(profile.hero)$('#avatar').src=H[profile.hero].src;
 else $('#avatar').removeAttribute('src');
}
function settings(){
 const choices=Object.keys(H).sort((x,y)=>label(x).localeCompare(label(y),'ko'));
 modal('<h2>프로필 설정</h2>','<form id="settings"><label>표시 이름<input maxlength="22" id="displayName" autocomplete="off" placeholder="내 전적" value="'+esc(profile.name)+'"></label>'+
 '<label>대표 영웅<span class="heroChoose"><span id="avatarPreview"></span><input type="search" id="findAvatar" aria-label="대표 영웅 검색" placeholder="이름, 별명 검색" autocomplete="off"><select aria-label="대표 영웅 선택" id="avatarChoice">'+opt('','기본 아이콘',profile.hero)+choices.map(c=>opt(c,label(c),profile.hero)).join('')+'</select></span></label>'+
 '<p class="fine">표시 이름과 대표 영웅은 이 브라우저에만 저장됩니다. 게임 계정과 연결되지 않습니다.</p>'+
 '<div class="actions">'+btn('action','profileReset','기본값 복원','reset')+'<button type="submit" class="primary">저장</button></div></form>');
 const picker=$('#avatarChoice');
 function preview(){
   $('#avatarPreview').innerHTML=picker.value?pic(picker.value,42):'<svg aria-hidden="true"><use href="#crest"/></svg>'
 }
 const find=$('#findAvatar');
 function searchAvatar(){
  const found=searchHeroes(choices,find.value),chosen=found.includes(picker.value)?picker.value:find.value.trim()&&found.length?found[0]:'';
  picker.innerHTML=opt('','기본 아이콘',chosen)+found.map(c=>opt(c,label(c),chosen)).join('');
  preview()
 }
 find.oninput=searchAvatar;
 preview();picker.onchange=preview;
 $('#settings [data-action=profileReset]').onclick=()=>{find.value='';picker.value='';$('#displayName').value='';searchAvatar()};
 $('#settings').onsubmit=e=>{
   e.preventDefault();
   profile=checkProfile({name:$('#displayName').value,hero:picker.value});
   renderProfile();dlg.close();
   try{localStorage.setItem(profileKey,JSON.stringify(profile))}
   catch{const msg=document.createElement('div');msg.className='fresh';msg.textContent='브라우저 저장이 차단되어 이번 창에만 적용됩니다.';document.body.append(msg);setTimeout(()=>msg.remove(),4000)}
 }
}
const availableSources=()=>Object.entries(srcname).filter(([k])=>all.some(r=>r.s===k));
let last,lastScored;
function initStats(){
for(const r of all){
 for(const [k,b,z,p] of [['L','i','l','P'],['R','j','r','Q']]){
  r[z]=r[b]===null?[]:r[k].filter((c,i)=>c&&r[b]!==i);
  r[p]=r.B.slice(p==='P'?0:2,p==='P'?2:4).filter(Boolean)
 }
 r.full=r.l.length===4&&r.r.length===4&&r.L.every(Boolean)&&r.R.every(Boolean);
 r.draft=r.L.some(Boolean)||r.R.some(Boolean);
}
const days=[...new Set(all.filter(r=>r.t).map(r=>r.t.slice(0,10)))].reverse();
$('#period').innerHTML=opt('all','전체 기간','all')+[10,20,50,100].map(x=>opt(x,'최근 '+x+'전')).join('')+days.map(x=>opt(x,x.replaceAll('-','.'))).join('');
renderProfile();
last=all.at(-1)||{t:''};lastScored=all.filter(r=>r.rating).at(-1);
$('#stamp').innerHTML='<div>'+(lastScored?'마지막 확인 승점':'저장된 경기')+'</div><div class="rank"><b>'+nfmt(lastScored?.rating||all.length)+'</b><span>'+(lastScored?'점':'전')+'</span></div><div><i class="status"></i>'+((lastScored||last).t?esc((lastScored||last).t.slice(0,16).replaceAll('-','.'))+' 기준':all.length?'기록 기준':'첫 경기 대기 중')+'</div>';
}
initStats();
let src='all',tab='home',chart='rating',a=all,ho='both',basis='play',hq='',role='',elem='',floor=0,sort='count',asc=false,combo='l2',pairMin=3,pairSort='count',pairAsc=false,filter=[],pg=1,gameQ='',result='',rule='',gMode='any',gPage=1,ban='both',chartData=[],downloads=[],groups=[],historyStack=[];
const scope=()=>{let res=all.filter(r=>src==='all'||r.s===src),per=$('#period').value,ord=$('#order').value;
 if(per!=='all')res=per.includes('-')?res.filter(r=>r.t.startsWith(per)):res.slice(-Number(per));
 return res.filter(r=>ord==='all'||(ord==='unknown'?r.first==null:r.first===(ord==='first')))};
function gid(g,title){return groups.push({g,title})-1}
function statBtn(g,title,txt,cls='num'){return btn('group',gid(g,title),txt,cls)}
function gameRow(r,small=false){
 let t=stamp(r),point=r.rating?nfmt(r.rating):'',score=point?point+(r.delta?'<small class="'+(r.delta>0?'win':'loss')+'">'+(r.delta>0?'+':'')+r.delta+'</small>':'<small>승점</small>'):'';
 return btn('match',r.n,'<div class="result '+(r.win?'win':'loss')+'">'+(r.win?'승리':'패배')+'<small>'+esc(t)+'</small></div>'+
 (!small?'<div class="name">'+esc(r.opponent||srcname[r.s])+'<small>'+order(r)+(r.rule?' · '+esc(r.rule):'')+'</small></div>':'')+
 '<div class="twoteams">'+(r.draft?team(r,'L',small?32:41)+vs+team(r,'R',small?32:41):'<span class="muted">'+(r.quit?'상대 통신 종료 · 픽 전 승리':'결과만 기록')+'</span>')+'</div>'+
 (!small?'<span class="axislabel gameorder">'+(r.full?'':r.draft?'일부 미확인':'')+'</span>':'')+
 '<div class="mpoint">'+score+'</div>'+icon('arrow'),'matchrow'+(small?' compact':''))
}
function overview(){
 let w=won(a),t=a.length,last=a.slice(-10),run=0;
 for(const r of [...a].reverse()){if(r.win!==a.at(-1).win||r.n!==a.at(-1).n-run||r.s!==a.at(-1).s)break;run++}
 const side=b=>{let s=a.filter(r=>r.first===b);return !s.length&&b===null?'':'<div class="statrow"><span>'+(b===null?'미확인':b?'선픽':'후픽')+'</span><small>'+wl(s)+'</small><b>'+wr(s)+'</b></div>'};
 return panel(head('승패 요약<span>'+t+'전</span>',run>=2?'<span class="pill">'+run+(a.at(-1).win?'연승':'연패')+'</span>':'')+
 '<div class="mainnum"><div class="ring" style="--pc:'+wr(a)+'"><div><small>승률</small><b>'+wr(a)+'</b></div></div><div class="breakout"><div class="bigwl"><b class="win">'+w+'승</b><i></i><b class="loss">'+(t-w)+'패</b></div>'+side(true)+side(false)+side(null)+'</div></div>'+
 '<div class="form"><div class="row"><span>최근 '+last.length+'전　'+wl(last)+'</span><small>최근 경기 →</small></div><div class="strip">'+last.map(r=>'<button class="'+(r.win?'win':'loss')+'" data-match="'+r.n+'" title="'+esc(stamp(r))+'">'+(r.win?'승':'패')+'</button>').join('')+'</div></div>')
}
function trend(){
 const scored=a.filter(r=>r.rating),rolling=chart==='rate'||!scored.length,series=rolling?a:scored,span=Math.min(a.length,20);
 const data=series.map((r,i)=>{let list=rolling?a.slice(Math.max(0,i-span+1),i+1):[];return {r,v:rolling?rate(list)*100:r.rating,list}}).filter(d=>!rolling||d.list.length===span||a.length<=20);
 const values=data.map(d=>d.v), hi=rolling?100:Math.ceil((Math.max(...values)+4)/10)*10,lo=rolling?0:Math.floor((Math.min(...values)-4)/10)*10,top=values.at(-1);
 let svg='<defs><linearGradient id="area" x1="0" x2="0" y1="0" y2="1"><stop stop-color="#4279e3" stop-opacity=".20"/><stop offset="1" stop-color="#4279e3" stop-opacity=".01"/></linearGradient></defs>',labels='';
 for(let i=0;i<5;i++){let y=i*25;labels+='<span class="y" style="bottom:'+y+'%">'+(rolling?y+'%':nfmt(Math.round(lo+(hi-lo)*i/4)))+'</span>';svg+='<path d="M0 '+(200-y*2)+'H700" fill="none" stroke="'+(i===2?'#cbd7ea':'#e7ecf4')+'" stroke-dasharray="'+(i===2?'4 4':'none')+'"/>'}
 let segments=[];data.forEach((d,i)=>{d.x=data.length===1?50:100*i/(data.length-1);d.y=(d.v-lo)/(hi-lo)*100;if(!i||!rolling&&(data[i-1].r.s!==d.r.s||data[i-1].r.n+1!==d.r.n))segments.push([]);segments.at(-1).push(d)});
 for(let seg of segments){
 let line=seg.map(d=>(d.x*7).toFixed(2)+' '+(200-d.y*2).toFixed(2)).join(' L');
 if(seg.length===1)svg+='<circle cx="'+seg[0].x*7+'" cy="'+(200-seg[0].y*2)+'" r="3" fill="#487ee8"/>';
 else svg+='<path d="M'+line+' L'+seg.at(-1).x*7+' 200 H'+seg[0].x*7+' Z" fill="url(#area)"/><path d="M'+line+'" fill="none" stroke="#4279e3" stroke-width="2.3" vector-effect="non-scaling-stroke" stroke-linecap="round" stroke-linejoin="round"/>'}
 chartData=data;const meta=rolling?'<span>최근 '+span+'전 <b>'+top.toFixed(1)+'%</b></span><span>선택 구간 내 최대 '+span+'경기씩 집계</span>':'<span>마지막 <b>'+nfmt(top)+'</b></span><span>최고 <b>'+nfmt(Math.max(...values))+'</b></span><span>최저 <b>'+nfmt(Math.min(...values))+'</b></span><span class="push">'+scored.length+'전 확인</span>';
 const labelsAt=[...new Set([0,.25,.5,.75,1].map(x=>Math.round((data.length-1)*x)))].map(i=>'<span>'+esc(stamp(data[i].r))+'</span>').join('');
 return panel(head('전적 추이',tabs('chart',scored.length?{rating:'승점',rate:'승률'}:{rate:'승률'},rolling?'rate':'rating'))+'<div class="chartarea"><div class="chartmeta">'+meta+'</div><div id="plot" class="plot" aria-label="경기별 '+(rolling?'승률':'승점')+' 추이">'+labels+'<svg aria-hidden="true" preserveAspectRatio="none" viewBox="0 0 700 200">'+svg+'</svg><div class="guide" hidden></div><div class="pin" style="left:'+data.at(-1).x+'%;bottom:'+data.at(-1).y+'%"></div><div class="pop" hidden></div></div><div class="ticks">'+labelsAt+'</div></div>')
}
function chartEvents(){
 const el=$('#plot');if(!el)return;let pin=el.querySelector('.pin'),pop=el.querySelector('.pop'),line=el.querySelector('.guide');
 function move(e){let rect=el.getBoundingClientRect(),d=chartData[Math.max(0,Math.min(chartData.length-1,Math.round((e.clientX-rect.left)/rect.width*(chartData.length-1))))];
 pin.style.left=line.style.left=d.x+'%';pin.style.bottom=d.y+'%';line.hidden=pop.hidden=false;
 pop.innerHTML='<span>'+esc(stamp(d.r))+'</span><br><b>'+(d.list.length?wr(d.list)+' · '+wl(d.list):nfmt(d.v)+'점 · '+(d.r.win?'승리':'패배'))+'</b><br><span>눌러서 경기 보기</span>';
 pop.style.left='min(calc(100% - '+pop.offsetWidth+'px), max(0px, calc('+d.x+'% - '+pop.offsetWidth/2+'px)))';pop.style.top=d.y>55?'47%':'0';return d.r}
 el.onpointermove=move;el.onpointerleave=()=>{line.hidden=pop.hidden=true;pin.style.left=chartData.at(-1).x+'%';pin.style.bottom=chartData.at(-1).y+'%'};el.onclick=e=>detailGame(move(e))
}

function heroStats(rows,s){
 const z=s.toLowerCase(),k=s==='L'?'i':'j';
 return asGroups(rows,r=>r[s]).map(([c,g])=>{
  const play=g.filter(r=>r[z].includes(c)),ban=g.filter(r=>r[s][r[k]]===c),prot=g.filter(r=>r[s][2]===c),eligible=g.filter(r=>r[k]!=null);
  return {c,g,play,ban,prot,eligible,pick:g.length,num:play.length,wr:rate(play),w:won(play),br:eligible.length?ban.length/eligible.length:-1,protected:prot.length,name:label(c)}
 })
}
function hd(k,t,isPair=false){
 const active=(isPair?pairSort:sort)===k,inverted=isPair?pairAsc:asc;
 return '<th>'+btn(isPair?'psort':'sort',k,t,active?'sorted'+(inverted?' asc':''):'')+'</th>'
}
function rank(items,key,up){return items.sort((x,y)=>{if(x[key]===-1&&y[key]!==-1)return 1;if(y[key]===-1&&x[key]!==-1)return -1;return (up?1:-1)*(x[key]-y[key])||y.count-x.count||y.num-x.num||y.pick-x.pick||0})}
function heroTable(s='L',small=false){
 let rows=a.filter(r=>r[s].some(Boolean)),stats=heroStats(rows,s);
 if(small)stats=rank(stats,'pick',false).slice(0,7);
 else stats=rank(stats.filter(v=>hit(v.c,hq)&&v.num>=floor&&(!role||H[v.c].role===role)&&(!elem||H[v.c].element===elem)),sort,asc);
 if(!stats.length)return empty();
 return '<div class="scroll"><table><thead><tr><th class="rankno">#</th><th class="tl">영웅</th>'+
 (small?'<th>픽</th><th>최종 밴</th><th>출전 전적</th><th>승률</th>':hd('pick','픽 · 픽률')+hd('br','밴 · 밴률')+hd('protected','3픽 보호')+hd('num','출전')+hd('w','내 승패')+hd('wr','내 승률')+'<th class="tc">'+(s==='L'?'함께 출전':'맞상대한 내 영웅')+'</th>')+'</tr></thead><tbody>'+
 stats.map((v,i)=>{const c=v.c,x=H[c],short=small?'':elms[x.element]+' · '+roles[x.role],mates=small?[]:asGroups(v.play,r=>r.l.filter(id=>id!==c)).slice(0,3);
 return '<tr><td class="rankno">'+(i+1)+'</td><td class="tl">'+hero(c,s,short,38,small)+'</td><td>'+statBtn(v.g,label(c)+' 픽',v.pick+'')+(small?'':' <small> '+pct(v.pick,rows.length)+'</small>')+'</td><td>'+statBtn(v.ban,label(c)+' 최종 밴',v.ban.length+'')+(small?'':' <small> '+pct(v.ban.length,v.eligible.length)+'</small>')+'</td>'+
 (small?'':'<td>'+statBtn(v.prot,label(c)+' 3픽 보호',v.protected+'')+'</td><td>'+v.num+'</td>')+'<td>'+statBtn(v.play,label(c)+' 출전',wl(v.play))+'</td><td>'+ratebar(v.play)+'</td>'+
 (small?'':'<td class="tc">'+mates.map(([id,grp])=>statBtn(grp,sn(c)+(s==='L'?' + ':' vs ')+sn(id),pic(id,31,'',' · '+wl(grp)))).join(' ')+'</td>')+'</tr>'}).join('')+'</tbody></table></div>'
}
// Each game contributes at most once per side. Both columns count the local player's wins.
function sideBySide(rows,mode){
 const sides=mode==='play'?['l','r']:['L','R'], data=new Map;
 for(const [i,k] of sides.entries()){
  for(const [c,g] of asGroups(rows,r=>r[k])){
   if(!data.has(c))data.set(c,{c,left:[],right:[]});
   data.get(c)[i?'right':'left']=g
  }
 }
 return [...data.values()].map(({c,left,right})=>({c,left,right,count:left.length+right.length,
  ln:left.length,rn:right.length,lw:left.length?won(left):-1,rw:right.length?won(right):-1,
  lwr:rate(left),rwr:rate(right)}))
}
const compactCompare=matchMedia('(max-width:760px)');
function sizeCompare(){
 for(const th of $all('.compare th[scope=colgroup]'))th.colSpan=compactCompare.matches?2:3
}
compactCompare.addEventListener('change',sizeCompare);
function compareTable(){
 const play=basis==='play',used=play?'출전':'픽',left=play?'내가 썼을 때':'내가 픽했을 때',right=play?'상대로 만났을 때':'상대가 픽했을 때';
 const stats=rank(sideBySide(a,basis).filter(v=>hit(v.c,hq)&&Math.max(v.ln,v.rn)>=floor&&
  (!role||H[v.c].role===role)&&(!elem||H[v.c].element===elem)),sort,asc);
 if(!stats.length)return empty('조건에 맞는 영웅이 없습니다.');
 function metrics(c,g,title){
  if(!g.length)return '<td class="muted">0</td><td class="muted">—</td><td class="muted">—</td>';
  const n=gid(g,label(c)+' · '+title);
  return '<td>'+btn('group',n,g.length,'num')+'</td><td>'+btn('group',n,wl(g),'num')+'</td><td>'+btn('group',n,ratebar(g),'statlink')+'</td>'
 }
 const headings=k=>hd(k+'n',used)+hd(k+'w','내 승패')+hd(k+'wr','내 승률');
 return '<div class="scroll"><table class="compare" aria-label="영웅별 양 팀 내 승률 비교"><thead><tr><th rowspan="2" class="rankno">#</th><th rowspan="2" class="tl">'+btn('sort','count','영웅 · 총 '+used,sort==='count'?'sorted'+(asc?' asc':''):'')+'</th>'+
 '<th colspan="3" scope="colgroup" class="mine">'+left+'</th><th colspan="3" scope="colgroup" class="theirs">'+right+'</th></tr><tr>'+headings('l')+headings('r')+'</tr></thead><tbody>'+
 stats.map((v,i)=>'<tr data-code="'+esc(v.c)+'"><td class="rankno">'+(i+1)+'</td><td class="tl">'+
 hero(v.c,v.ln?'L':'R',v.count+'전',36,true)+'</td>'+metrics(v.c,v.left,left)+metrics(v.c,v.right,right)+'</tr>').join('')+
 '</tbody></table></div>'
}
function heroes(){
 return panel(head('영웅 분석<span>'+a.filter(r=>r.draft).length+'전</span>',tabs('side',{both:'양 팀 비교',L:'내 영웅',R:'상대 영웅'},ho))+
 '<div class="tool">'+(ho==='both'?tabs('basis',{play:'실제 출전',pick:'5인 픽'},basis):'')+search('hq',hq)+sel('role',{'':'모든 직업',...roles},role,'직업')+sel('elem',{'':'모든 속성',...elms},elem,'속성')+sel('floor',{0:'전체 영웅',1:'1전 이상',3:'3전 이상',5:'5전 이상',10:'10전 이상',20:'20전 이상'},floor,'한쪽 팀 최소 경기 수')+'<span class="push fine">'+(ho==='both'?'양쪽 모두 내 승률입니다. 숫자를 누르면 해당 경기를 볼 수 있습니다.':'영웅 이름을 누르면 조합과 상대별 전적을 볼 수 있습니다.')+'</span></div>'+
 (ho==='both'?compareTable()+note((basis==='play'?'최종 밴을 확인한 팀의 실제 출전 영웅만 집계합니다.':'최종 밴된 영웅까지 포함해 선택한 5명을 집계합니다.')+' 최소 경기 수는 어느 한쪽이 충족하면 표시합니다. — 표시는 해당 기록이 없다는 뜻입니다.'):
 heroTable(ho)+note('픽률은 해당 팀의 픽 기록이 있는 경기 기준입니다. 밴률은 최종 밴이 확인된 해당 영웅의 픽 중 밴된 비율입니다. '+(ho==='R'?'상대 영웅을 만났을 때의 내 승률입니다.':'승률에는 실제 출전 경기만 포함합니다.'))))
}
function rowgroup(g,t,body){return statBtn(g,t,body,'linebtn row')}
function miniGroups(title,arr,s,limit=6){
 return panel(head(title,'','toolshead')+(arr.length?arr.slice(0,limit).map(([c,g])=>rowgroup(g,title+' · '+label(c),'<span class="hero">'+pic(c,32)+esc(sn(c))+'</span><small>'+wl(g)+'</small>'+ratebar(g,false))).join(''):empty('해당 기록이 없습니다.')))
}
function home(){
 const rules=asGroups(a,r=>[r.rule||'미확인']);
 const duo=asGroups(a,r=>combos([...r.l].sort(),2).map(cs=>cs.join('|'))).slice(0,5);
 return '<div class="grid summary">'+overview()+trend()+'</div>'+gap+
 '<div class="grid bottomgrid">'+panel(head('자주 픽한 영웅',more('heroes'))+heroTable('L',true)+note('승률은 최종 밴을 제외한 실제 출전 기준입니다.'))+
 panel(head('최근 경기',more('games'),'outline')+a.slice(-7).reverse().map(r=>gameRow(r,true)).join('')+note(icon('shield')+' 3픽 보호　 <b class="loss">⁄</b> 최종 밴　 왼쪽이 내 팀입니다.'))+'</div>'+gap+
 '<div class="grid">'+panel(head('자주 쓴 2인 조합',more('teams'))+(duo.length?duo.map(([k,g])=>{let ids=k.split('|');return rowgroup(g,ids.map(sn).join(' + '),'<span class="hero">'+ids.map(c=>pic(c,32)).join('')+esc(ids.map(sn).join(' + '))+'</span><small>'+wl(g)+'</small>'+ratebar(g,false))}).join(''):empty()))+
 panel(head('개전 규칙별 전적','<small>기록 화면 기준</small>')+rules.map(([k,g])=>rowgroup(g,'개전 규칙 · '+k,'<span class="hero">'+esc(k)+'</span><small>'+wl(g)+'</small>'+ratebar(g))).join(''))+'</div>'+gap+
 (availableSources().length>1?panel(head('출처별 전적','<small>기간·선후픽 필터 적용 전</small>')+'<div class="sourceStats row">'+[['all',srcname.all],...availableSources()].map(([k])=>{let g=all.filter(r=>k==='all'||r.s===k);return btn('src',k,'<small>'+srcname[k]+' · '+g.length+'전</small><b>'+wr(g)+'</b>　'+wl(g))}).join('')+'</div>'+note('출처를 선택하면 해당 기록만 볼 수 있습니다.')):'')
}
function summaryTiles(stats){return '<div class="tileline">'+stats.map(([title,g])=>statBtn(g,title,'<span>'+esc(title)+'</span><b class="'+cssrate(g)+'">'+wr(g)+'</b><small>'+g.length+'전 · '+wl(g)+'</small>','')).join('')+'</div>'}
function detailHero(key){
 let s=key[0],z=s.toLowerCase(),c=key.slice(1),other=s==='L'?'r':'l',v=heroStats(a,s).find(x=>x.c===c),h=H[c],g=v?v.play:[],opp=s==='L'?'R':'L';
 const nav=tabs('inspect',{['L'+c]:'내 픽',['R'+c]:'상대 픽'},key);
 const count=a.filter(r=>r[s].some(Boolean)).length;
 const summary=summaryTiles([['출전',g],['선픽일 때',g.filter(x=>x.first===true)],['후픽일 때',g.filter(x=>x.first===false)],['3픽 보호',v?.prot||[]]]);
 const teamgroups=asGroups(g,r=>r[z].filter(o=>o!==c)),enemies=asGroups(g,r=>r[other]);
 let slots=Array.from({length:5},(_,i)=>{let grp=g.filter(r=>r[s][i]===c);return rowgroup(grp,label(c)+' '+(i+1)+'픽','<span class="hero">'+(i+1)+'픽'+(i===2?' '+icon('shield'):'')+'</span><small>'+wl(grp)+'</small>'+ratebar(grp))}).join('');
 const text=v?'<div class="inline">'+statBtn(v.g,label(c)+' 픽',v.pick+'픽 · '+pct(v.pick,count),'choice')+statBtn(v.ban,label(c)+' 최종 밴',v.ban.length+'밴 · '+pct(v.ban.length,v.eligible.length),'choice')+statBtn(v.play,label(c)+' 출전',v.num+'전 보기 '+icon('arrow'),'choice')+'</div>':'';
 modal('<div class="hero">'+pic(c,47)+'<span>'+esc(h.name)+'<small>'+elms[h.element]+' · '+roles[h.role]+' · '+h.rarity+'성</small></span></div>','<div class="head">'+nav+text+'</div>'+(v?summary+
 '<div class="dialogbody"><div class="fine">'+(s==='R'?'상대가 이 영웅을 출전시킨 경기의 내 승률을 표시합니다.':'내 영웅의 실제 출전을 기준으로 집계합니다.')+' 영웅과 픽 순서를 누르면 해당 경기를 확인할 수 있습니다.</div>'+gap+
 '<div class="cols">'+miniGroups(s==='L'?'함께 출전한 영웅':'함께 나온 상대 영웅',teamgroups,s)+miniGroups(s==='L'?'자주 맞붙은 영웅':'내가 꺼낸 영웅',enemies,opp)+'</div>'+gap+
 '<div class="cols">'+panel(head('픽 순서별 성적','','toolshead')+slots)+miniGroups(s==='L'?'상대하기 어려웠던 영웅':'내가 이긴 조합의 영웅',enemies.filter(x=>x[1].length>=3).sort((x,y)=>(s==='L'?1:-1)*(rate(x[1])-rate(y[1]))),opp,5)+'</div>'+note('상성 표는 3전 이상 함께 나온 영웅만 비교합니다. 밴, 다른 동료, 장비와 개전 규칙도 결과에 영향을 줍니다.')+'</div>':empty('선택한 쪽의 픽 기록이 없습니다.')))
}
function pagination(n,current,key='pg'){
 if(n<2)return '';
 let low=Math.max(1,Math.min(current-2,n-4)),items=[];
 for(let i=low;i<=Math.min(n,low+4);i++)items.push(i);
 return '<div class="pager">'+btn(key,1,'«')+btn(key,Math.max(1,current-1),'‹')+items.map(i=>btn(key,i,i,i===current?'on':'')).join('')+btn(key,Math.min(n,current+1),'›')+btn(key,n,'»')+'</div>'
}
function comboRow(ids,cross){
 const imgs=ids.map(c=>pic(c,34)).join(cross?vs:'');
 return '<span class="lineup"><span class="portraits">'+imgs+'</span><span class="txt">'+esc(ids.map(sn).join(cross?' vs ':' + '))+'</span></span>'
}
const filterNames={l:'내 출전',r:'상대 출전',L:'내 픽',R:'상대 픽'};
const initials=t=>normalize(t).replace(/[가-힣]/g,c=>'ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ'[Math.floor((c.charCodeAt(0)-44032)/588)]);
function searchHeroes(ids,query){
 const q=normalize(query);
 if(!q)return ids;
 const scored=[];
 for(const c of ids){
  const names=[label(c),sn(c),...H[c].alias].map(normalize);
  const rank=names.includes(q)?0:names.some(n=>n.startsWith(q))?1:names.some(n=>n.includes(q))?2:
   /^[ㄱ-ㅎ]+$/.test(q)&&names.some(n=>initials(n).includes(q))?3:4;
  if(rank<4)scored.push({c,rank})
 }
 return scored.sort((x,y)=>x.rank-y.rank).map(x=>x.c)
}
function teamSelect(s){
 const title=s==='L'?'내 영웅':'상대 영웅';
 return '<div class="heroPicker"><label class="search">'+icon('search')+'<input type="text" id="add'+s+'" data-team="'+s+'" role="combobox" aria-label="'+title+' 추가" aria-controls="list'+s+'" aria-expanded="false" aria-autocomplete="list" autocomplete="off" placeholder="'+title+' · 이름, 별명"></label>'+
 '<div id="list'+s+'" role="listbox" aria-label="'+title+'" hidden></div></div>'
}
function setupPickers(){
 for(const input of $all('.heroPicker input')){
  const side=input.dataset.team,s=join==='play'?side.toLowerCase():side,list=$('#list'+side);
  const counts=new Map(asGroups(a,r=>r[s]));
  const ids=[...counts.keys()].filter(c=>!filter.some(f=>f.c===c)).sort((x,y)=>label(x).localeCompare(label(y),'ko'));
  let selected=-1,matches=[];
  function close(){
   list.hidden=true;input.setAttribute('aria-expanded','false');input.removeAttribute('aria-activedescendant')
  }
  function choose(i){
   const c=matches[i];if(!c||filter.some(f=>f.c===c))return;
   close();filter.push({s,c});pairMin=1;pg=1;draw()
  }
  function highlight(n){
   if(!matches.length)return;
   if(selected>=0)list.children[selected].setAttribute('aria-selected','false');
   selected=(n+matches.length)%matches.length;
   const el=list.children[selected];el.setAttribute('aria-selected','true');
   input.setAttribute('aria-activedescendant',el.id);
   list.scrollTop=Math.max(el.offsetTop+el.offsetHeight-list.clientHeight,Math.min(el.offsetTop,list.scrollTop))
  }
  function open(){
   matches=searchHeroes(ids,input.value);selected=-1;
   input.removeAttribute('aria-activedescendant');input.setAttribute('aria-expanded','true');
   list.innerHTML=matches.map((c,i)=>'<div role="option" id="'+list.id+'-'+i+'" data-index="'+i+'" aria-selected="false">'+
    pic(c,29)+'<span>'+esc(label(c))+(sn(c)!==label(c)?'<small> · '+esc(sn(c))+'</small>':'')+'</span><small>'+counts.get(c).length+'전</small></div>').join('')||'<div class="fine">일치하는 영웅이 없습니다.</div>';
   list.hidden=false;list.scrollTop=0;if(input.value.trim())highlight(0)
  }
  input.onfocus=open;
  input.onclick=()=>{if(list.hidden)open()};
  input.oninput=open;
  input.onblur=close;
  input.onkeydown=e=>{
   if(e.isComposing||e.keyCode===229)return;
   if(e.key==='Escape'){e.preventDefault();close();input.value=''}
   if(e.key==='ArrowDown'||e.key==='ArrowUp'){
    e.preventDefault();if(list.hidden)open();
    highlight(selected<0?(e.key==='ArrowDown'?0:-1):selected+(e.key==='ArrowDown'?1:-1))
   }
   if(e.key==='Enter'&&!list.hidden){e.preventDefault();choose(selected>=0?selected:0)}
  };
  list.onmousedown=e=>e.preventDefault();
  list.onclick=e=>{const opt=e.target.closest('[data-index]');if(opt)choose(Number(opt.dataset.index))}
 }
}
function teams(){
 const g=a.filter(r=>r.draft&&filter.every(({s,c})=>r[s].includes(c)));
 const cross=combo==='vs',z=combo[0],size=Number(combo[1]),selIds=filter.filter(f=>f.s===z).map(f=>f.c);
 downloads=g;const sym=cross?' vs ':' + ';
 const arr=asGroups(g,r=>cross?r.l.flatMap(l=>r.r.map(b=>l+'|'+b)):combos([...r[z]].sort(),size).filter(cs=>selIds.length>=size||selIds.every(c=>cs.includes(c))).map(cs=>cs.join('|')));
 let cells=rank(arr.filter(([k,b])=>b.length>=pairMin).map(([k,b])=>({ids:k.split('|'),g:b,count:b.length,wr:rate(b),w:won(b),num:b.length})),pairSort,pairAsc),max=Math.ceil(cells.length/15);pg=Math.min(Math.max(1,max),pg);
 const chips=filter.map(({s,c},i)=>btn('rm',i,pic(c,26)+esc(filterNames[s]+' · '+sn(c))+icon('close'),'chip '+(s.toLowerCase()==='r'?'r':''))).join('');
 const groupName=filter.length?filter.map(({s,c})=>filterNames[s]+' · '+sn(c)).join(' + '):'전체 조합';
 const summary='<div class="conditionSummary">'+(g.length?statBtn(g,groupName,
  '<strong>'+g.length+'전</strong><span>'+wl(g)+'</span>'+ratebar(g,false)+'<span>경기 보기</span>'+icon('arrow'),'choice'):
  '<span class="fine">조건에 맞는 경기가 없습니다.</span>')+'</div>';
 return panel(head('조합 · 상대 분석<span>'+g.length+'전</span>')+
 '<div class="tool">'+sel('join',{play:'최종 출전',pick:'밴 포함 픽'},join,'분석 기준')+teamSelect('L')+teamSelect('R')+btn('action','clearFilters','조건 해제','reset')+(chips?'<div class="chips" style="width:100%">'+chips+'</div>':'')+summary+'</div>'+
 note('선택한 영웅이 모두 포함된 경기의 내 승률입니다. 아래 조합 순위는 해당 경기의 최종 출전 기준입니다.')+
 '<div class="head">'+tabs('combo',{l2:'내 2인',l3:'내 3인',l4:'내 4인',r2:'상대 2인',r3:'상대 3인',vs:'맞대결'},combo)+sel('pairMin',{1:'1전 이상',2:'2전 이상',3:'3전 이상',5:'5전 이상',10:'10전 이상'},pairMin,'최소 경기')+'</div>'+
 (cells.length?'<div class="scroll"><table><thead><tr><th class="tl">'+(cross?'내 영웅 vs 상대 영웅':'함께 출전한 영웅')+' · '+cells.length+'개</th>'+hd('count','경기',true)+hd('w','내 승패',true)+hd('wr','내 승률',true)+'<th>선픽 승률</th><th>후픽 승률</th></tr></thead><tbody>'+
 cells.slice((pg-1)*15,pg*15).map(({ids,g,count})=>{let t=ids.map(sn).join(sym);return '<tr><td class="tl">'+statBtn(g,t,comboRow(ids,cross))+'</td><td>'+count+'</td><td>'+statBtn(g,t,wl(g))+'</td><td>'+ratebar(g)+'</td>'+[true,false].map(b=>{let v=g.filter(r=>r.first===b);return '<td>'+statBtn(v,t+(b?' 선픽':' 후픽'),wr(v)+' <small>('+v.length+'전)</small>')+'</td>'}).join('')+'</tr>'}).join('')+'</tbody></table></div>'+pagination(max,pg):empty('해당 조합이 없습니다. 최소 경기 수를 낮추거나 조건을 해제해 주세요.')),'teamPanel')
}
let join='play';

function bans(){
 let sections=[['내가 한 프리밴',r=>r.P],['상대가 한 프리밴',r=>r.Q],['내가 최종 밴한 상대',r=>[r.R[r.j]]],['최종 밴된 내 영웅',r=>[r.L[r.i]]],['내 3픽 보호',r=>[r.L[2]]],['상대 3픽 보호',r=>[r.R[2]]]];
 let make=(title,get,i)=>{
  const b=a.filter(r=>get(r).some(Boolean)),list=asGroups(b,get),s=i===2?'R':'L';
  return panel(head(title+'<span>'+b.length+'전</span>')+(list.length?'<div class="scroll"><table><thead><tr><th class="tl">영웅</th><th>횟수 · 비중</th><th>내 승패</th><th>내 승률</th></tr></thead><tbody>'+list.slice(0,ban==='both'?8:undefined).map(([c,g])=>'<tr><td class="tl">'+statBtn(g,title+' · '+label(c),pic(c,34)+esc(sn(c)),'hero')+'</td><td>'+g.length+' <small>'+pct(g.length,b.length)+'</small></td><td>'+statBtn(g,label(c)+' · '+title,wl(g))+'</td><td>'+ratebar(g,false)+'</td></tr>').join('')+'</tbody></table></div>':empty()))
 };
 return panel(head('밴과 보호픽',tabs('ban',{both:'주요 영웅',full:'전체 영웅'},ban))+note('영웅을 누르면 해당 기록을 볼 수 있습니다. 비중은 각 항목을 확인한 경기 기준이고, 프리밴은 한 팀이 한 경기에 두 명을 고를 수 있습니다.'))+gap+
 '<div class="grid">'+sections.map(([t,fn],i)=>make(t,fn,i)).join('')+'</div>'
}
function listForGames(){
 return a.filter(r=>!result||r.win===(result==='w')).filter(r=>!rule||(r.rule||'미확인')===rule).filter(r=>{
 if(!gameQ.trim())return true;
 let t=normalize(gameQ);
 const map={any:[...r.L,...r.R,...r.B],L:r.L,R:r.R,l:r.l,r:r.r,A:[r.L[2]],Z:[r.R[2]],X:[r.R[r.j]],Y:[r.L[r.i]],pre:r.B};
 return map[gMode].some(c=>hit(c,t))||gMode==='any'&&[r.opponent,stamp(r),r.t,r.memo].filter(Boolean).some(v=>normalize(v).includes(t))})
}
function games(){
 let g=listForGames();downloads=g;let max=Math.ceil(g.length/15);gPage=Math.min(Math.max(max,1),gPage);
 return panel(head('경기 기록<span>'+g.length+'전　'+wl(g)+'　'+wr(g)+'</span>','<span class="tagline">'+icon('shield')+' 3픽 보호 <b class="loss">⁄</b> 최종 밴　왼쪽이 내 팀입니다.</span>')+
 '<div class="tool">'+search('gq',gameQ,all.some(r=>r.opponent)?'영웅 · 상대 닉네임 · 경기 번호':'영웅 · 날짜 · 시각 검색')+sel('gMode',{any:'모든 기록',...filterNames,pre:'프리밴'},gMode,'검색 영역')+sel('res',{'':'승패 전체',w:'승리',l:'패배'},result,'결과')+sel('rule',{'':'개전 규칙 전체',지원:'지원',특수:'특수',방어:'방어',저항:'저항','표시 없음':'표시 없음',미확인:'미확인'},rule,'개전 규칙')+btn('action','clearGames','조건 해제','reset')+'</div><div class="games outline" style="border-top:1px solid var(--line)">'+(g.length?[...g].reverse().slice((gPage-1)*15,gPage*15).map(r=>gameRow(r)).join(''):empty())+'</div>'+pagination(max,gPage,'gp')+note('경기를 누르면 양 팀의 프리밴, 픽 순서, 최종 밴과 저장된 화면을 확인할 수 있습니다. 시각은 한국 시간 기준입니다.'))
}
const dlg=$('#detail');
function modal(title,body,replace=false){
 if(dlg.open&&!replace)historyStack.push([$('#contents').innerHTML,dlg.scrollTop]);
 $('#contents').innerHTML='<div class="hdr">'+(historyStack.length?btn('action','back','‹ 이전','choice'):'')+title+'<button class="close" aria-label="닫기" data-action="close">'+icon('close')+'</button></div>'+body;
 if(!dlg.open)dlg.showModal();dlg.scrollTop=0
}
function detailGame(r){
 const side=(k,b,p,me)=>{
 let pre=r.B.slice(p,p+2),start=r.first===null?null:r.first===me;
 return panel('<div class="sidehead '+(me?'win':'loss')+'">'+(me?'<span class="name">'+esc(profile.name||'내 팀')+'</span>':esc(r.opponent||'상대 팀'))+' <small>'+(start==null?'순서 미확인':start?'선픽':'후픽')+'</small><div class="inline push"><small>프리밴</small>'+pre.map(c=>c?mini(c,k):pic(c,30)).join('')+'</div></div>'+
 r[k].map((c,i)=>'<div class="pickrow '+(r[b]===i?'ban':'')+'"><span>'+(i+1)+'</span>'+hero(c,k,'',36)+'<small class="push '+(r[b]===i?'loss':i===2?'win':'')+'">'+(r[b]===i?'최종 밴':i===2?icon('shield')+' 보호':r[b]!=null?'출전':'밴 미상')+'</small></div>').join(''))
 };
 const names={draft:'프리밴 · 픽',final:'최종 픽',lineup:'실제 출전',result:'결과 화면'};
 const sub=[r.t||'#'+r.id,srcname[r.s],r.rule?'개전 규칙 '+r.rule:'',r.rating?nfmt(r.rating)+'점'+(r.delta?' ('+(r.delta>0?'+':'')+r.delta+')':''):''].filter(Boolean);
 let seq='';
 if(r.first!=null&&r.draft){
 const main=r.first?r.L:r.R,sec=r.first?r.R:r.L;
 seq='<h3>전체 픽 순서</h3><p class="fine">'+[main[0],sec[0],sec[1],main[1],main[2],sec[2],sec[3],main[3],main[4],sec[4]].map((id,i)=>'<b class="'+([0,3,4,7,8].includes(i)===r.first?'win':'loss')+'">'+esc(sn(id))+'</b>').join(' → ')+'</p>'
 }
 modal('<h2 class="'+(r.win?'win':'loss')+'">'+(r.win?'승리':'패배')+'<span>'+esc(stamp(r))+'</span></h2>','<div class="dialogbody"><div class="subline">'+sub.map(v=>'<span class="pill">'+esc(v)+'</span>').join('')+'</div>'+gap+
 (r.draft?'<div class="detailsides">'+side('L','i',0,true)+side('R','j',2,false)+'</div>':empty(r.quit?'픽 전 상대 통신 종료로 승리했습니다.':'결과만 남은 경기입니다.'))+seq+
 (r.memo?'<p class="mnote">'+esc(r.memo)+'</p>':'')+
 (r.img?'<h3>기록 화면</h3><div class="gallery">'+Object.entries(r.img).map(([k,u])=>'<a href="'+esc(u)+'" target="_blank" rel="noopener"><img src="'+esc(u)+'" alt="'+names[k]+'">'+names[k]+' ↗</a>').join('')+'</div>':'')+
 '<div class="fine">'+(r.est?'선후픽은 저장 화면에서 보완했습니다. ':'')+(r.fixed?.length?'캡처에서 복원한 영웅 · '+r.fixed.map(c=>esc(label(c))).join(', ')+'':'')+'</div></div>')
}
function groupDetails(idx,page=1){
 const {title,g}=groups[idx];let max=Math.ceil(g.length/10);
 modal('<h2>'+esc(title)+'<span>'+g.length+'전　'+wl(g)+'　'+wr(g)+'</span></h2>','<div class="games">'+([...g].reverse().slice((page-1)*10,page*10).map(r=>gameRow(r)).join('')||empty())+'</div>'+pagination(max,page,'listpage').replaceAll('data-listpage="','data-listpage="'+idx+':'),page!==1||$('#contents [data-listpage^="'+idx+':"]')!==null&&dlg.open)
}
function info(){
 const num=all.filter(r=>r.draft).length;
 const rows=availableSources().map(([k,t])=>{
   const g=all.filter(r=>r.s===k);
   return '<tr><td class="tl">'+esc(t)+'</td><td>'+g.length+'전</td><td>'+wl(g)+'</td><td>'+wr(g)+'</td></tr>'
 }).join('');
 modal('<h2>전적 집계 기준</h2>','<div class="dialogbody"><h3>내 컴퓨터의 전적</h3><p>결과를 확인한 '+all.length+'경기를 집계했습니다. 게임에서 표시하는 전체 시즌 전적과 다를 수 있습니다.</p>'+
 (rows?'<div class="scroll"><table><thead><tr><th class="tl">출처</th><th>기록</th><th>승패</th><th>승률</th></tr></thead><tbody>'+rows+'</tbody></table></div>':'')+
 '<h3>화면 판독</h3><p>픽을 확인한 경기는 '+num+'전입니다. 승패만 확인한 경기는 전체 승률에 포함합니다. 판독을 보완한 영웅과 선후픽은 경기 상세에 표시합니다. 캡처가 흐리거나 화면이 가려지면 일부 정보가 누락되거나 잘못 표시될 수 있습니다.</p>'+
 '<h3>영웅과 조합</h3><p>픽률은 팀별 픽 기록이 있는 경기 중 해당 영웅을 고른 비율입니다. 최종 밴률은 해당 영웅을 고르고 최종 밴을 확인한 경기 중 그 영웅이 밴된 비율입니다. 3픽 보호도 분모에 포함합니다.</p>'+
 '<p>영웅과 조합의 승률은 실제 출전 기준입니다. 영웅 분석에서 5인 픽을 선택하면 최종 밴된 영웅도 포함합니다. 상대 통계도 내 승률을 표시합니다. 프리밴은 팀별로 집계하며, 미확인 영웅은 제외합니다. 한 경기가 여러 조합에 포함될 수 있습니다.</p>'+
 '<h3>추이와 필터</h3><p>승점은 확인한 값만 표시합니다. 승률 추이는 선택한 구간 내 최근 최대 20경기를 기준으로 계산합니다. 기간과 선후픽을 순서대로 적용하며, 날짜가 없는 기록은 특정 날짜를 조회할 때 제외합니다.</p>'+
 '<h3>저장과 공유</h3><p>자동 기록기가 새 결과를 저장하면 이 화면도 갱신됩니다. 상세 창이 열려 있으면 닫을 때 반영합니다. 전적 파일과 CSV에는 개인 기록이, 원본 캡처에는 닉네임 등이 들어갈 수 있으니 공유하기 전에 확인해 주세요.</p></div>')
}
function onboarding(){
 const pending=DB.pending>0;
 return panel('<div class="onboarding"><svg aria-hidden="true"><use href="#crest"/></svg><h2>'+(pending?'경기 결과를 기다리고 있어요':'첫 경기를 기록해 보세요')+'</h2>'+
 '<p>'+(pending?'승패가 확인되면 여기에 경기 결과를 표시합니다.':'자동 기록기를 켜고 STOVE PC 클라이언트에서 월드 아레나를 진행하세요.')+'<br>게임 창은 최소화하지 말고 열어 두세요. 저장된 경기는 자동으로 반영됩니다.</p>'+
 btn('action','profile','프로필 설정','choice')+'</div>')
}
function draw(){
 const sources=availableSources(),multiple=sources.length>1;
 if(!multiple||!sources.some(([k])=>k===src))src='all';
 a=scope();groups=[];downloads=a;
 $('#sources').hidden=!multiple;
 $('#sources').innerHTML=multiple?[['all',srcname.all],...sources].map(([k,t])=>btn('src',k,t,k===src?'on':'')).join(''):'';
 $('.filters').hidden=!all.length;
 $all('nav button').forEach(b=>b.classList.toggle('on',b.dataset.tab===tab));
 $('#stage').innerHTML=!all.length?onboarding():a.length?({home,heroes,teams,bans,games}[tab])():panel(empty('조건에 맞는 경기가 없습니다. 기간 또는 선후픽을 변경하세요.')+'<div style="text-align:center;padding-bottom:30px">'+btn('action','reset','전체 보기','choice')+'</div>');
 $('[data-action=download]').disabled=!downloads.length;
 $('#foot').innerHTML='완료 '+all.length+'전 · 중복 제외 '+DB.dupes+'건 · 결과 대기 '+DB.pending+'건'+(DB.invalid?' · 형식 오류 '+DB.invalid+'건':'')+(last.t?'　|　마지막 기록 '+esc(last.t.slice(0,16))+' (KST)':'')+'<br>비공식 월드 아레나 기록기 · 이 컴퓨터에 저장된 경기 기준';
 chartEvents();if(tab==='teams')setupPickers();if(tab==='heroes')sizeCompare()
}
function download(){
 const cells=v=>{let s=String(v??'');if(/^[=+@\-\t\r]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"'};
 const names=['출처','경기 시각(KST)','기록 ID','상대','내 승패','내 순서','승점','개전 규칙','내 프리밴 1','내 프리밴 2','상대 프리밴 1','상대 프리밴 2',...[1,2,3,4,5].map(n=>'내 '+n+'픽'),...[1,2,3,4,5].map(n=>'상대 '+n+'픽'),'밴된 내 영웅','내가 밴한 상대','내 출전','상대 출전','메모'];
 const csv=[names,...downloads.map(r=>[srcname[r.s],r.t,r.id,r.opponent,r.win?'승':'패',order(r),r.rating,r.rule,...[...r.B,...r.L,...r.R,r.L[r.i],r.R[r.j]].map(c=>c?label(c):''),r.l.map(label).join(' · '),r.r.map(label).join(' · '),r.memo])].map(row=>row.map(cells).join(',')).join('\r\n');
 const url=URL.createObjectURL(new Blob(['\uFEFF',csv],{type:'text/csv;charset=utf-8'})),link=document.createElement('a');
 link.href=url;link.download='월드아레나_전적_'+downloads.length+'전.csv';link.click();setTimeout(()=>URL.revokeObjectURL(url),10000)
}

function clearGames(){gameQ=result=rule='';gMode='any';gPage=1}
function clean(){hq=role=elem='';ho='both';basis='play';floor=0;sort='count';asc=false;pairMin=3;pairAsc=false;pairSort='count';combo='l2';join='play';filter=[];pg=1;ban='both';clearGames()}
clean();
function back(){if(!historyStack.length){dlg.close();return}const [s,y]=historyStack.pop();$('#contents').innerHTML=s;dlg.scrollTop=y}
document.addEventListener('click',e=>{
 const b=e.target.closest('button');if(!b||b.disabled)return;const d=b.dataset;
 if(d.action==='close'){dlg.close();return}
 if(d.action==='back'){back();return}
 if(d.action==='info'){info();return}
 if(d.action==='profile'){settings();return}
 if(b.closest('#settings'))return;
 if(d.action==='download'){download();return}
 if(d.hero||d.inspect){detailHero(d.hero||d.inspect);return}
 if(d.match){detailGame(all[Number(d.match)-1]);return}
 if(d.group!=null){groupDetails(+d.group);return}
 if(d.listpage){groupDetails(...d.listpage.split(':').map(Number));return}
 if(d.tab){tab=d.tab;clean()}
 if(d.src){src=d.src;pg=gPage=1;}
 if(d.action==='reset'){src='all';$('#period').value=$('#order').value='all';clean()}
 if(d.action==='clearFilters'){filter=[];pg=1}
 if(d.action==='clearGames')clearGames();
 if(d.chart)chart=d.chart;
 if(d.side&&d.side!==ho){ho=d.side;sort=ho==='both'?'count':'pick';asc=false}
 if(d.basis)basis=d.basis;
 if(d.sort){asc=sort===d.sort?!asc:false;sort=d.sort}
 if(d.psort){pairAsc=pairSort===d.psort?!pairAsc:false;pairSort=d.psort;pg=1}
 if(d.combo){combo=d.combo;pg=1}
 if(d.rm!=null){filter.splice(Number(d.rm),1);pg=1}
 if(d.ban)ban=d.ban;
 if(d.gp)gPage=+d.gp;if(d.pg)pg=+d.pg;
 draw();
 if(d.gp||d.pg||d.tab||d.src)window.scrollTo({top:d.tab||d.src?0:Math.max(0,$('#stage').getBoundingClientRect().top+scrollY-15),behavior:'instant'})
});
document.addEventListener('change',e=>{
 const id=e.target.id,v=e.target.value;
 if(e.target.tagName!=='SELECT'||e.target.closest('#settings'))return;
 switch(id){
 case 'role':role=v;break;case 'elem':elem=v;break;case 'floor':floor=+v;break;
 case 'res':result=v;break;case 'rule':rule=v;break;case 'gMode':gMode=v;break;
 case 'pairMin':pairMin=+v;break;
 case 'join':
  join=v;
  for(const f of filter)f.s=join==='play'?f.s.toLowerCase():f.s.toUpperCase();
  break;
 }
 gPage=pg=1;draw()
});
let typing=false;
document.addEventListener('compositionstart',()=>typing=true);
document.addEventListener('compositionend',e=>{typing=false;updateSearch(e)});
function updateSearch(e){
 if(typing||e.isComposing)return;let t=e.target;if(!['hq','gq'].includes(t.id))return;
 let pos=t.selectionStart,id=t.id;if(id==='hq')hq=t.value;else{gameQ=t.value;gPage=1}
 draw();let input=$('#'+id);input.focus({preventScroll:true});input.setSelectionRange(pos,pos)
}
document.addEventListener('input',updateSearch);
dlg.addEventListener('close',()=>{historyStack=[];$('#contents').innerHTML=''});
dlg.addEventListener('click',e=>{if(e.target===dlg){let box=dlg.getBoundingClientRect();if(e.clientX<box.left||e.clientX>box.right||e.clientY<box.top||e.clientY>box.bottom)dlg.close()}});
draw();
let waiting=null, pendingLoad=false;
function readSidecar(name){
 const script=document.createElement('script');
 script.src='./'+name+'.js?v='+Date.now();
 script.onload=script.onerror=()=>{script.remove();if(name==='arena_matches')pendingLoad=false};
 document.head.append(script);
}
function tick(){
 if(document.hidden||location.protocol!=='file:'||pendingLoad)return;
 readSidecar('arena_revision')
}
window.arenaCheck=rev=>{
 if(rev<=DB.revision||waiting&&rev<=waiting.revision||pendingLoad)return;
 pendingLoad=true;readSidecar('arena_matches')
};
window.arenaLoad=feed=>{
 if(!feed||feed.revision<=DB.revision||!Array.isArray(feed.matches))return;
 waiting=feed;applyUpdate()
};
function applyUpdate(){
 if(!waiting||dlg.open||typing||document.activeElement?.matches('.heroPicker input[aria-expanded=true]'))return;
 const active=document.activeElement, focus=active?.tagName==='INPUT'?active.id:null,pos=focus?active.selectionStart:0,prev=all.length,coord=scrollY;
 const oldperiod=$('#period').value;
 Object.assign(DB,waiting);waiting=null;
 all.splice(0,all.length,...visibleMatches(DB.matches));initStats();
 if([...$('#period').options].some(o=>o.value===oldperiod))$('#period').value=oldperiod;
 draw();if(focus&&$('#'+focus)){$('#'+focus).focus({preventScroll:true});$('#'+focus).setSelectionRange(pos,pos)}
 window.scrollTo(0,coord);
 if(all.length>prev){const hint=document.createElement('div');hint.className='fresh';hint.setAttribute('role','status');hint.textContent='전적 갱신  ·  '+(all.length-prev)+'경기 추가  ·  누적 '+all.length+'전';document.body.append(hint);setTimeout(()=>hint.remove(),3200)}
}
dlg.addEventListener('close',()=>setTimeout(applyUpdate,0));
document.addEventListener('visibilitychange',()=>{if(!document.hidden){applyUpdate();tick()}});
window.addEventListener('pageshow',tick);
setInterval(()=>{applyUpdate();tick()},3200);

