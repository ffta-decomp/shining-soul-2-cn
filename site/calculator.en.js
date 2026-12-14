const $=s=>document.querySelector(s);
const values=Array(80).fill(0), elements=new Map();
const settings=globalThis.SS2_SITE_SETTINGS||{defaultEdition:1,editions:[[0,"Original AU2P"],[1,"Plus"]],correctedLabel:"Plus fix"};
settings.editions=settings.editions.map(([id,name])=>[id,id===0?"Original AU2P":name]);
const definitions=[
['basic',57,'Edition',settings.defaultEdition,settings.editions],['basic',56,'Fighter knife charge rule',1,[[0,'Original'],[1,'Enhanced fix']]],
['basic',0,'Class',5,'classes'],['basic',1,'Weapon type',6,'weapons'],['basic',2,'Attack path',5,[[0,'Normal attack'],[5,'Charged attack']]],
['basic',27,'Attribute input',0,[[0,'Native attack values'],[1,'Stats and equipment totals']]],
['basic',3,'Native attack base (s16)',356,-32768,32767],['basic',4,'Native bonus (s16)',224,-32768,32767],
['basic',5,'Charge tier q',7,0,7],['basic',58,'Knife spin i (0 = startup)',1,0,8],['basic',8,'Attacker +0xB2 raw value',0,0,65535],['basic',12,'Target defense',8,0,65535],
['basic',10,'Native critical parameter (s16)',16,-32768,32767],['basic',18,'Critical roll (0–127)',127,0,127],['basic',19,'Damage roll (0–49)',25,0,49],
['stats',28,'Strength STR (with bonuses)',100,0,32767],['stats',29,'Dexterity DEX (with bonuses)',20,0,32767],['stats',30,'Intelligence INT (with bonuses)',224,0,32767],['stats',31,'Vitality VIT (with bonuses)',100,0,32767],
['stats',32,'Weapon base attack (+0x9C)',80,0,255],['stats',33,'Weapon enhancement',0,0,255],['stats',34,'Equipment/buff attack total',0,-32768,32767],['stats',35,'Equipment/buff defense total',0,-32768,32767],['stats',36,'Equipment/buff critical total',0,-32768,32767],['stats',50,'Armor base defense',0,0,255],['stats',51,'Armor enhancement',0,0,510],['stats',52,'Shield base defense',0,0,255],['stats',53,'Shield enhancement',0,0,255],['stats',54,'Helmet base defense',0,0,255],['stats',55,'Helmet enhancement',0,0,255],
['advanced',9,'0x200000 attack flag',0,[[0,'Off'],[2097152,'On (non-charge)']]],['advanced',6,'magic +0x28',0,0,65535],['advanced',7,'mind +0x122 (unidentified)',0,0,65535],
['advanced',15,'Attack element',0,[[0,'None'],...Array.from({length:7},(_,i)=>[i+1,`Element ${i+1}`])]],['advanced',16,'Target resistance (s16)',0,-32768,32767],
['advanced',20,'noCrit path',0,[[0,'Normal critical check'],[1,'noCrit: divisor 1000']]],['advanced',21,'Warrior special attack',0,[[0,'Off'],[1,'On']]],['advanced',13,'Target kind',0,0,65535],
['advanced',22,'Ninja backstab skill',0,[[0,'Off'],[1,'On']]],['advanced',24,'Backstab eligibility',1,[[0,'Original: direction comparison'],[1,'Enhanced: actual rear 180°']]],
['advanced',11,'Player facing 0–7',6,0,7],['advanced',14,'Enemy facing 0–7',6,0,7],['advanced',25,'Player X relative to enemy',12,-100000,100000],['advanced',26,'Player Y relative to enemy',0,-100000,100000],
['advanced',23,'Knife snapshot tier',7,0,7],['advanced',38,'Target race +0x226',0,[[0,'Other'],[1,'Race 1'],[2,'Race 2']]],['advanced',37,'Race 1 bonus /10 (0 disables)',0,0,255],['advanced',39,'Race 2 bonus /10 (0 disables)',0,0,255]];
function field(group,index,label,value,options,min,max){
 const l=document.createElement('label');l.textContent=label;
 const e=document.createElement(Array.isArray(options)?'select':'input');e.id=`input-${index}`;
 if(Array.isArray(options))for(const [v,t] of options){const o=document.createElement('option');o.value=v;o.textContent=t;e.append(o);}
 else{e.type='number';e.min=options;e.max=min;e.step=1;}
 values[index]=value;e.value=value;l.append(e);$(`#${group}`).append(l);elements.set(index,e);
 e.addEventListener('input',()=>{const v=Number(e.value);if(!e.checkValidity()||!Number.isInteger(v)){ $('#status').textContent='Enter an integer within the allowed range.';return;}values[index]=v;if(index===57){values[56]=v===0?0:1;values[24]=v===0?0:1;elements.get(56).value=values[56];elements.get(24).value=values[24];}if(index===15&&targetResists){values[16]=v?targetResists[Math.min(v,6)-1]:0;elements.get(16).value=values[16];}update();});
}
let wasm, catalog, targetResists;
try{
 const [data,bytes]=await Promise.all([fetch('calculator-data.json').then(r=>{if(!r.ok)throw Error('Data loading failed');return r.json();}),fetch('calculator.wasm').then(r=>{if(!r.ok)throw Error('Core loading failed');return r.arrayBuffer();})]);
 data.skill_names=[['Sword','Axe','Spear','Shield','Armor','Item boost','Counter','Tactics'],['Staff','Fire','Ice','Lightning','Cyclone','Flame','Magic shield','Meditation'],['Bow','Spear','Range','Charm','Anti-air','Summon','Critical','Recovery'],['Axe','Flail','Shield','Armor','Break armor','Breath','Weaken','Magic resistance'],['Staff','Flail','Heal','Protection','Resistance','Blessing','Light shield','Meditation'],['Claw','Knife','Dodge','Critical','Counter','Fighting spirit','Stun','Recovery'],['Staff','Dark breath','Poison burst','Dark ring','Transform','Sword dance','Drain','Meditation'],['Sword','Knife','Critical','Falling objects','Shadow bind','Speed','Decoy','Assassination']]; catalog=data; wasm=(await WebAssembly.instantiate(bytes)).instance.exports;
 for(const [g,i,l,v,o,min,max] of definitions)field(g,i,l,v,o==='classes'?data.classes.map(x=>[x.id,x.key.replaceAll("_"," ")]):o==='weapons'?data.weapon_types.map(x=>[x.subtype,x.key]):o,min,max);
 for(let i=0;i<8;i++)field('skills',40+i,`Skill ${i} raw level`,0,0,8);
 $('#provenance').textContent=`Region ${data.source.region} · WASM SHA-256 ${data.wasm_sha256}`;
 $('#claw').onclick=()=>preset(false);$('#knife').onclick=()=>preset(true);
 const params=new URLSearchParams(location.search);
 const defense=Number(params.get('defense')),resists=(params.get('resists')||'').split(',').map(Number),race=Number(params.get('race'));
 if(params.has('defense')&&Number.isInteger(defense)&&defense>=0&&defense<=65535&&resists.length===6&&resists.every(x=>Number.isInteger(x)&&x>=-32768&&x<=32767)){
  values[12]=defense;elements.get(12).value=defense;targetResists=resists;
  values[38]=race===1||race===2?race:0;elements.get(38).value=values[38];
  $('#target-profile').textContent='Target: '+(params.get('target')||'External input')+'; selecting an element fills its resistance.';
 }
 $('#controls').addEventListener('submit',e=>e.preventDefault());update();
}catch(e){$('#status').textContent=`Loading failed: ${e.message}. Please retry.`;const retry=document.createElement('button');retry.textContent='Reload';retry.onclick=()=>location.reload();$('#status').append(retry);}
function run(v){v.forEach((x,i)=>wasm.set_input(i,x));wasm.calculate();return Array.from({length:32},(_,i)=>wasm.get_output(i));}
function range(critical){const v=[...values];v[18]=critical?0:127;v[27]=0;v[3]=values[27]?run(values)[0]:values[3];v[4]=values[27]?values[30]:values[4];v[10]=critical?126:-2;const result=[];for(let i=0;i<50;i++){v[19]=i;result.push(run(v)[10]);}return `${Math.min(...result)}–${Math.max(...result)}`;}
function update(){
 for(let i=0;i<8;i++)elements.get(40+i).parentElement.firstChild.textContent=`${catalog.skill_names[values[0]][i]}（${i}）`;
 const supported=catalog.weapon_skills.filter(x=>x.class_id===values[0]).map(x=>x.weapon_subtype);
 for(const o of elements.get(1).options)o.textContent=catalog.weapon_types.find(x=>x.subtype===Number(o.value)).key+(supported.includes(Number(o.value))?'':' (no weapon skill for this class)');
 const applicable=values[0]===5&&values[1]===8&&values[2]===5;
 const spin=elements.get(58);
 spin.disabled=!applicable||!values[56];
 spin.max=values[5]+1;
 if(values[58]>values[5]+1)spin.value=values[58]=values[5]+1;
 const r=run(values);
 if(r[31]){$('#result').textContent='No valid calculation';$('#ranges').replaceChildren();$('#stages').replaceChildren();$('#status').textContent='Power and defense are both zero; native division is undefined.';return;}
 $('#charge-rule').textContent=applicable?(values[56]?'Plus 0.10A · A×(q+8−max(0,i−1))/8. Set the snapshot separately.':'Original: A×(q+5)/4; knife snapshot postprocessing remains.'):'The knife charge fix only applies to Fighter knife charge.';
 const p=Math.max(0,Math.min(128,(values[27]?r[2]:values[10])+2));
 $('#status').textContent=`Ready · native critical chance ${values[20]?'no critical hits on this path':`${p}/128（${(p/128*100).toFixed(2)}%）`}`;
 $('#result').textContent=`${r[10]} damage`;
 $('#ranges').innerHTML=values[20]?`<p class="range">noCrit <strong>${range(false)}</strong></p>`:`<p class="range">Normal <strong>${range(false)}</strong></p><p class="range">Critical <strong>${range(true)}</strong></p>`;
 const stages=[['Derived attack',values[27]?r[0]:'Manual input '+values[3]],['Derived defense',r[1]],['Derived critical parameter',r[2]],['Base max SP / HP contribution',`${r[3]} / ${r[11]}`],['Attack power P',r[4]],['Critical divisor',r[5]],['After attack, defense and roll',r[6]],['After element',r[7]],['After passives / backstab',r[8]],['After knife snapshot',r[9]],['After race modifier',r[10]]];
 $('#stages').replaceChildren();const dl=document.createElement('dl');for(const [a,b]of stages){const row=document.createElement('div'),dt=document.createElement('dt'),dd=document.createElement('dd');dt.textContent=a;dd.textContent=b;row.append(dt,dd);dl.append(row);}$('#stages').append(dl);
 // Restore selected sample after range enumeration.
 run(values);$('#replay').textContent='';
}
function preset(knife){targetResists=undefined;$('#target-profile').textContent='';values.fill(0);Object.assign(values,{0:5,1:knife?8:6,2:5,3:knife?349:356,4:224,5:7,10:16,12:8,18:127,19:25,23:7,24:0,56:0,57:0});for(const [i,e]of elements)e.value=values[i];update();$('#replay').textContent=knife?'Historical original-rule sample: 319 + 730 + 1852 + 1012 + 788 + 1012 + 817 + 840 + 933 = 8303; first snapshot 0, next eight 7. The result is a single selected roll.':'Historical original-rule sample: 832 + 389 + 553 = 1774, three hits and one critical. The result is a single selected roll.';}
