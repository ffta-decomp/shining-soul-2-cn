const $=s=>document.querySelector(s);
let data, difficulty='normal';
try{
 const r=await fetch('enemy-stats.json');if(!r.ok)throw Error(`HTTP ${r.status}`);data=await r.json();const names=await (await fetch('enemy-names-en.json')).json();for(const row of data.rows){row.name=names[String(row.template_index%197)]||`Actor template ${row.spawn_id}`;row.weapon_name=`Attack resource ${row.weapon_id}`;row.identity_label=({catalog_enemy:'Catalog enemy',variant:'Variant',boss:'Boss',boss_part:'Boss part',boss_minion:'Boss minion',boss_controller:'Boss controller',boss_clone:'Player clone',npc:'NPC',scene_object:'Scene object',tutorial:'Tutorial actor',unresolved:'Unconfirmed'})[row.identity_kind]||'Unconfirmed';row.identity.note=names._identity_notes[String(row.template_index%197+1)];if(row.table_value_warning)row.table_value_warning='Scripts or dynamic behavior can change these base values.';}
 if(data.rows.length!==394||data.rows.filter(x=>x.difficulty==='normal').length!==197||data.rows.filter(x=>x.difficulty==='advanced').length!==197)throw Error('Template count mismatch');
 $('#source').textContent=`Region AU2P · baseline ROM SHA-256 ${data.source.rom_sha256} · Metadata SHA-256 ${data.input_hashes['enemies.json']}`;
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
}catch(e){$('#status').textContent=`Loading failed: ${e.message}`;const b=document.createElement('button');b.textContent='Reload';b.onclick=()=>location.reload();$('#status').append(b);}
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
 const level=Number($('#level').value),players=Number($('#players').value);if(!Number.isInteger(level)||level<1||level>200){$('#status').textContent='Enter a player level from 1 to 200.';return;}
 const q=$('#search').value.trim().toLowerCase(),mode=difficulty,kind=$('#kind').value,sort=$('#sort').value;
 const rows=data.rows.filter(r=>r.difficulty===mode&&(kind==='all'||r.identity_kind===kind)&&(!q||(r.name+' '+r.identity.note).toLowerCase().includes(q)||String(r.spawn_id)===q||String(r.template_index)===q));
 const value=r=>sort==='hp'||sort==='attack'?r.party[players-1][sort]:sort==='xp'?r.xp[level-1]:r[sort];
 rows.sort((a,b)=>sort==='template_index'?a.template_index-b.template_index:value(b)-value(a)||a.template_index-b.template_index);
 $('#count').textContent=`${mode==='normal'?'Normal':'Advanced'} · Showing ${rows.length} / 197 · ${players} players · level ${level}`;$('#status').textContent='Normal and advanced templates loaded';
 const fragment=document.createDocumentFragment();
 for(const r of rows){
  const tr=document.createElement('tr');
  const vals=[r.name,r.spawn_id,r.template_index,r.party[players-1].hp,r.sp,r.party[players-1].attack,r.defense,...r.resist,r.xp[level-1],`${r.weapon_name}（${r.weapon_id}）`,r.identity_label];
  vals.forEach((v,i)=>{const td=document.createElement(i===0?'th':'td');td.textContent=v;if(i===0){td.scope='row';const detail=document.createElement('details'),summary=document.createElement('summary'),note=document.createElement('p'),confidence=document.createElement('p');summary.textContent='Role and evidence';note.textContent=r.identity.note;confidence.textContent='Confidence: '+({confirmed:'Direct evidence',catalog:'Catalog link',inferred:'Inferred; not fully replayed',role_confirmed_name_pending:'Role confirmed; name or story conditions pending',unknown:'Unconfirmed'}[r.identity.confidence]||r.identity.confidence);detail.append(summary,note,confidence);if(r.table_value_warning){const warning=document.createElement('p');warning.textContent=r.table_value_warning;detail.append(warning);}for(const evidence of r.identity.evidence){const p=document.createElement('p');if(evidence.startsWith('https://')){const link=document.createElement('a');link.href=evidence;link.textContent='Scene name reference';link.className='inline-link';p.append(link);}else p.textContent=evidence;detail.append(p);}td.append(detail);}tr.append(td);});
  const td=document.createElement('td'),a=document.createElement('a');a.className='inline-link';a.textContent='Use as target';
  const p=new URLSearchParams({defense:String(r.defense),resists:r.resist.join(','),race:String(r.race),target:`${r.name} · ${r.difficulty==='normal'?'Normal':'Advanced'} · template ${r.template_index}`});p.set('lang','en');a.href='calculator.en.html?'+p.toString();if(['controller','dynamic','scene_actor','unresolved'].includes(r.identity.stat_scope))td.textContent='Check role details';else td.append(a);tr.append(td);fragment.append(tr);
 }
 $(`#rows-${mode}`).replaceChildren(fragment);
}
