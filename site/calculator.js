const $=s=>document.querySelector(s);
const values=Array(80).fill(0), elements=new Map();
const settings=globalThis.SS2_SITE_SETTINGS||{defaultEdition:1,editions:[[0,"原版 AU2P"],[1,"Plus"]],correctedLabel:"Plus 修正"};
const definitions=[
['basic',57,'版本',settings.defaultEdition,settings.editions],['basic',56,'格斗家匕首蓄力规则',1,[[0,'原版倍率'],[1,'增强版修正倍率']]],
['basic',0,'职业',5,'classes'],['basic',1,'武器类别',6,'weapons'],['basic',2,'攻击路径',5,[[0,'普通攻击'],[5,'蓄力攻击']]],
['basic',27,'属性输入模式',0,[[0,'原生派生攻击力'],[1,'四维与装备汇总']]],
['basic',3,'原生攻击力 base（s16）',356,-32768,32767],['basic',4,'原生 bonus（s16）',224,-32768,32767],
['basic',5,'蓄力段数 q',7,0,7],['basic',58,'转刀序号 i（0 为起手）',1,0,8],['basic',8,'攻击者 +0xB2 原始值',0,0,65535],['basic',12,'目标防御',8,0,65535],
['basic',10,'原生暴击参数（s16）',16,-32768,32767],['basic',18,'本次暴击抽样值（0–127）',127,0,127],['basic',19,'本次伤害抽样值（0–49）',25,0,49],
['stats',28,'力量 STR（含加成）',100,0,32767],['stats',29,'灵巧 DEX（含加成）',20,0,32767],['stats',30,'智力 INT（含加成）',224,0,32767],['stats',31,'体力 VIT（含加成）',100,0,32767],
['stats',32,'武器原始攻击（+0x9C）',80,0,255],['stats',33,'武器强化值',0,0,255],['stats',34,'装备／Buff 额外攻击汇总',0,-32768,32767],['stats',35,'装备／Buff 防御汇总',0,-32768,32767],['stats',36,'装备／Buff 暴击汇总',0,-32768,32767],['stats',50,'铠甲原始防御',0,0,255],['stats',51,'铠甲强化',0,0,510],['stats',52,'盾牌原始防御',0,0,255],['stats',53,'盾牌强化',0,0,255],['stats',54,'头盔原始防御',0,0,255],['stats',55,'头盔强化',0,0,255],
['advanced',9,'0x200000 攻击标记',0,[[0,'未设置'],[2097152,'已设置（非蓄力）']]],['advanced',6,'magic +0x28',0,0,65535],['advanced',7,'mind +0x122（未命名）',0,0,65535],
['advanced',15,'攻击元素字段',0,[[0,'无元素'],...Array.from({length:7},(_,i)=>[i+1,`元素 ${i+1}`])]],['advanced',16,'对应目标抗性（s16）',0,-32768,32767],
['advanced',20,'noCrit 路径',0,[[0,'正常暴击判定'],[1,'noCrit：分母 1000']]],['advanced',21,'战士特攻启用',0,[[0,'未启用'],[1,'已启用']]],['advanced',13,'目标 kind',0,0,65535],
['advanced',22,'忍者背刺技能启用',0,[[0,'未启用'],[1,'已启用']]],['advanced',24,'背刺资格规则',1,[[0,'原版：双方朝向差'],[1,'增强版：实际后方 180°']]],
['advanced',11,'玩家朝向 0–7',6,0,7],['advanced',14,'敌人朝向 0–7',6,0,7],['advanced',25,'玩家相对敌人 X',12,-100000,100000],['advanced',26,'玩家相对敌人 Y',0,-100000,100000],
['advanced',23,'本次匕首快照段数',7,0,7],['advanced',38,'目标种族字段 +0x226',0,[[0,'其他'],[1,'种族 1'],[2,'种族 2']]],['advanced',37,'对种族 1 特攻 /10 因子（0 关闭）',0,0,255],['advanced',39,'对种族 2 特攻 /10 因子（0 关闭）',0,0,255]];
function field(group,index,label,value,options,min,max){
 const l=document.createElement('label');l.textContent=label;
 const e=document.createElement(Array.isArray(options)?'select':'input');e.id=`input-${index}`;
 if(Array.isArray(options))for(const [v,t] of options){const o=document.createElement('option');o.value=v;o.textContent=t;e.append(o);}
 else{e.type='number';e.min=options;e.max=min;e.step=1;}
 values[index]=value;e.value=value;l.append(e);$(`#${group}`).append(l);elements.set(index,e);
 e.addEventListener('input',()=>{const v=Number(e.value);if(!e.checkValidity()||!Number.isInteger(v)){ $('#status').textContent='请填写字段范围内的整数。';return;}values[index]=v;if(index===57){values[56]=v===0?0:1;values[24]=v===0?0:1;elements.get(56).value=values[56];elements.get(24).value=values[24];}if(index===15&&targetResists){values[16]=v?targetResists[Math.min(v,6)-1]:0;elements.get(16).value=values[16];}update();});
}
let wasm, catalog, targetResists;
try{
 const [data,bytes]=await Promise.all([fetch('calculator-data.json').then(r=>{if(!r.ok)throw Error('数据加载失败');return r.json();}),fetch('calculator.wasm').then(r=>{if(!r.ok)throw Error('核心加载失败');return r.arrayBuffer();})]);
 catalog=data; wasm=(await WebAssembly.instantiate(bytes)).instance.exports;
 for(const [g,i,l,v,o,min,max] of definitions)field(g,i,l,v,o==='classes'?data.classes.map(x=>[x.id,x.name]):o==='weapons'?data.weapon_types.map(x=>[x.subtype,x.name]):o,min,max);
 for(let i=0;i<8;i++)field('skills',40+i,`技能 ${i} 原始等级`,0,0,8);
 $('#provenance').textContent=`区域 ${data.source.region} · WASM SHA-256 ${data.wasm_sha256}`;
 $('#claw').onclick=()=>preset(false);$('#knife').onclick=()=>preset(true);
 const params=new URLSearchParams(location.search);
 const defense=Number(params.get('defense')),resists=(params.get('resists')||'').split(',').map(Number),race=Number(params.get('race'));
 if(params.has('defense')&&Number.isInteger(defense)&&defense>=0&&defense<=65535&&resists.length===6&&resists.every(x=>Number.isInteger(x)&&x>=-32768&&x<=32767)){
  values[12]=defense;elements.get(12).value=defense;targetResists=resists;
  values[38]=race===1||race===2?race:0;elements.get(38).value=values[38];
  $('#target-profile').textContent='当前目标：'+(params.get('target')||'外部输入')+'；选择元素后自动读取对应抗性。';
 }
 $('#controls').addEventListener('submit',e=>e.preventDefault());update();
}catch(e){$('#status').textContent=`加载失败：${e.message}。请重试。`;const retry=document.createElement('button');retry.textContent='重新加载';retry.onclick=()=>location.reload();$('#status').append(retry);}
function run(v){v.forEach((x,i)=>wasm.set_input(i,x));wasm.calculate();return Array.from({length:32},(_,i)=>wasm.get_output(i));}
function range(critical){const v=[...values];v[18]=critical?0:127;v[27]=0;v[3]=values[27]?run(values)[0]:values[3];v[4]=values[27]?values[30]:values[4];v[10]=critical?126:-2;const result=[];for(let i=0;i<50;i++){v[19]=i;result.push(run(v)[10]);}return `${Math.min(...result)}–${Math.max(...result)}`;}
function update(){
 for(let i=0;i<8;i++)elements.get(40+i).parentElement.firstChild.textContent=`${catalog.skill_names[values[0]][i]}（${i}）`;
 const supported=catalog.weapon_skills.filter(x=>x.class_id===values[0]).map(x=>x.weapon_subtype);
 for(const o of elements.get(1).options)o.textContent=catalog.weapon_types.find(x=>x.subtype===Number(o.value)).name+(supported.includes(Number(o.value))?'':'（无本职业武器技能）');
 const applicable=values[0]===5&&values[1]===8&&values[2]===5;
 const spin=elements.get(58);
 spin.disabled=!applicable||!values[56];
 spin.max=values[5]+1;
 if(values[58]>values[5]+1)spin.value=values[58]=values[5]+1;
 const r=run(values);
 if(r[31]){$('#result').textContent='输入无有效结算';$('#ranges').replaceChildren();$('#stages').replaceChildren();$('#status').textContent='威力与防御同时为零，原生除法无定义。';return;}
 $('#charge-rule').textContent=applicable?(values[56]?'增强版修正（Plus 0.10A）· A×(q+8−max(0,i−1))/8。快照等级单独设置。':'当前使用原版：A×(q+5)/4；匕首快照后置修正仍保留。'):'匕首倍率修正仅作用于格斗家的匕首蓄力。';
 const p=Math.max(0,Math.min(128,(values[27]?r[2]:values[10])+2));
 $('#status').textContent=`计算核心已就绪 · 原生暴击机会 ${values[20]?'此路径无暴击':`${p}/128（${(p/128*100).toFixed(2)}%）`}`;
 $('#result').textContent=`${r[10]} 伤害`;
 $('#ranges').innerHTML=values[20]?`<p class="range">noCrit <strong>${range(false)}</strong></p>`:`<p class="range">普通 <strong>${range(false)}</strong></p><p class="range">暴击 <strong>${range(true)}</strong></p>`;
 const stages=[['人物派生攻击',values[27]?r[0]:'手动输入 '+values[3]],['人物派生防御',r[1]],['人物派生暴击参数',r[2]],['人物最大 SP / HP 基础贡献',`${r[3]} / ${r[11]}`],['攻击威力 P',r[4]],['暴击分母',r[5]],['攻防与随机后',r[6]],['元素后',r[7]],['被动／背刺后',r[8]],['匕首快照后',r[9]],['种族因子后',r[10]]];
 $('#stages').replaceChildren();const dl=document.createElement('dl');for(const [a,b]of stages){const row=document.createElement('div'),dt=document.createElement('dt'),dd=document.createElement('dd');dt.textContent=a;dd.textContent=b;row.append(dt,dd);dl.append(row);}$('#stages').append(dl);
 // Restore selected sample after range enumeration.
 run(values);$('#replay').textContent='';
}
function preset(knife){targetResists=undefined;$('#target-profile').textContent='';values.fill(0);Object.assign(values,{0:5,1:knife?8:6,2:5,3:knife?349:356,4:224,5:7,10:16,12:8,18:127,19:25,23:7,24:0,56:0,57:0});for(const [i,e]of elements)e.value=values[i];update();$('#replay').textContent=knife?'修正前的原版公式历史记录：319 + 730 + 1852 + 1012 + 788 + 1012 + 817 + 840 + 933 = 8303；首击快照 0，后八击快照 7。当前结果为选定的单次抽样。':'原版公式历史记录：832 + 389 + 553 = 1774，三次命中，一次暴击。当前结果为选定的单次抽样。';}
