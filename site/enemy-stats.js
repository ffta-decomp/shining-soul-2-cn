const $=s=>document.querySelector(s);
let data, difficulty='normal';
try{
 const r=await fetch('enemy-stats.json');if(!r.ok)throw Error(`HTTP ${r.status}`);data=await r.json();
 if(data.rows.length!==394||data.rows.filter(x=>x.difficulty==='normal').length!==197||data.rows.filter(x=>x.difficulty==='advanced').length!==197)throw Error('模板数量校验失败');
 $('#source').textContent=`区域 AU2P · 基线 ROM SHA-256 ${data.source.rom_sha256} · 元数据 SHA-256 ${data.input_hashes['enemies.json']}`;
 for(const mode of ['normal','advanced']){
  const tab=$(`#tab-${mode}`);tab.disabled=false;
  tab.addEventListener('click',()=>selectDifficulty(mode));
  tab.addEventListener('keydown',event=>{
   if(!['ArrowLeft','ArrowRight','Home','End'].includes(event.key))return;
   event.preventDefault();
   const next=event.key==='Home'?'normal':event.key==='End'?'advanced':mode==='normal'?'advanced':'normal';
   selectDifficulty(next);$(`#tab-${next}`).focus();
  });
 }
 for(const id of ['search','kind','players','level','sort'])$(`#${id}`).addEventListener('input',render);
 render();
}catch(e){$('#status').textContent=`加载失败：${e.message}`;const b=document.createElement('button');b.textContent='重新加载';b.onclick=()=>location.reload();$('#status').append(b);}
function selectDifficulty(mode){
 difficulty=mode;
 for(const bank of ['normal','advanced']){
  const active=bank===mode,tab=$(`#tab-${bank}`);
  tab.setAttribute('aria-selected',String(active));tab.tabIndex=active?0:-1;
  $(`#panel-${bank}`).hidden=!active;
 }
 render();
}
function render(){
 const level=Number($('#level').value),players=Number($('#players').value);if(!Number.isInteger(level)||level<1||level>200){$('#status').textContent='请输入 1–200 的整数人物等级。';return;}
 const q=$('#search').value.trim().toLowerCase(),mode=difficulty,kind=$('#kind').value,sort=$('#sort').value;
 const rows=data.rows.filter(r=>r.difficulty===mode&&(kind==='all'||r.identity_kind===kind)&&(!q||(r.name+' '+r.identity.note).toLowerCase().includes(q)||String(r.spawn_id)===q||String(r.template_index)===q));
 const value=r=>sort==='hp'||sort==='attack'?r.party[players-1][sort]:sort==='xp'?r.xp[level-1]:r[sort];
 rows.sort((a,b)=>sort==='template_index'?a.template_index-b.template_index:value(b)-value(a)||a.template_index-b.template_index);
 $('#count').textContent=`${mode==='normal'?'普通难度':'困难难度'} · 显示 ${rows.length} / 197 条 · ${players} 人 · 人物 Lv.${level}`;$('#status').textContent='普通与困难完整模板已加载';
 const fragment=document.createDocumentFragment();
 for(const r of rows){
  const tr=document.createElement('tr');
  const vals=[r.name,r.spawn_id,r.template_index,r.party[players-1].hp,r.sp,r.party[players-1].attack,r.defense,...r.resist,r.xp[level-1],`${r.weapon_name}（${r.weapon_id}）`,r.identity_label];
  vals.forEach((v,i)=>{const td=document.createElement(i===0?'th':'td');td.textContent=v;if(i===0){td.scope='row';const detail=document.createElement('details'),summary=document.createElement('summary'),note=document.createElement('p'),confidence=document.createElement('p');summary.textContent='用途与依据';note.textContent=r.identity.note;confidence.textContent='身份判定：'+({confirmed:'有直接依据',catalog:'图鉴直接关联',inferred:'根据关联推定，尚未完整回放',role_confirmed_name_pending:'用途已确认，专名或剧情条件仍待核实',unknown:'尚未确认用途'}[r.identity.confidence]||r.identity.confidence);detail.append(summary,note,confidence);if(r.table_value_warning){const warning=document.createElement('p');warning.textContent=r.table_value_warning;detail.append(warning);}for(const evidence of r.identity.evidence){const p=document.createElement('p');if(evidence.startsWith('https://')){const link=document.createElement('a');link.href=evidence;link.textContent='场景名称对照';link.className='inline-link';p.append(link);}else p.textContent=evidence;detail.append(p);}td.append(detail);}tr.append(td);});
  const td=document.createElement('td'),a=document.createElement('a');a.className='inline-link';a.textContent='设为目标';
  const p=new URLSearchParams({defense:String(r.defense),resists:r.resist.join(','),race:String(r.race),target:`${r.name} · ${r.difficulty==='normal'?'普通':'困难'} · 模板 ${r.template_index}`});a.href='calculator.html?'+p.toString();if(['controller','dynamic','scene_actor','unresolved'].includes(r.identity.stat_scope))td.textContent='按用途说明核对';else td.append(a);tr.append(td);fragment.append(tr);
 }
 $(`#rows-${mode}`).replaceChildren(fragment);
}
