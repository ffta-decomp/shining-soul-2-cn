(async()=>{
 const container=document.querySelector('#downloads');if(!container)return;
 try{
  const response=await fetch('releases.json');if(!response.ok)throw Error('manifest unavailable');
  const release=await response.json();if(release.status!=='published')return;
  const required=['eu_multilingual_html','eu_multilingual_bps','cn_html','cn_bps'];
  if(!release.version||release.input!=='AU2P-original'||!Array.isArray(release.assets)||release.assets.length!==4||required.some(id=>release.assets.filter(x=>x.id===id).length!==1))throw Error('incomplete release');
  const labels=window.SS2_LANG==='en'?{
   eu_multilingual_html:'EU multilingual enhancement · HTML patcher',eu_multilingual_bps:'EU multilingual enhancement · BPS',
   cn_html:'Chinese-only enhancement · HTML patcher',cn_bps:'Chinese-only enhancement · BPS'
  }:{eu_multilingual_html:'欧版多语言增强 · HTML 打补丁工具',eu_multilingual_bps:'欧版多语言增强 · BPS 补丁',
     cn_html:'中文专用增强 · HTML 打补丁工具',cn_bps:'中文专用增强 · BPS 补丁'};
  const links=[];
  for(const id of required){
   const asset=release.assets.find(x=>x.id===id),u=new URL(asset.url);
   const path=decodeURIComponent(u.pathname);
   if(u.protocol!=='https:'||u.host!=='github.com'||u.search||u.hash||!/^\/ffta-decomp\/shining-soul-2-cn\/releases\/download\//.test(path)||/(?:^|[^a-z])m[o]d(?:[^a-z]|$)|light.?dark.?soul/i.test(path)||!path.toLowerCase().endsWith(id.endsWith('_html')?'.html':'.bps'))throw Error('unapproved download URL');
   const a=document.createElement('a');a.href=u.href;a.textContent=labels[id];links.push(a);
  }
  const p=document.createElement('p');p.textContent=(window.SS2_LANG==='en'?'Verified release: ':'已验证发行：')+release.version;
  const note=document.createElement('p');note.textContent=window.SS2_LANG==='en'?'Both editions require an original EU AU2P ROM. Each HTML patcher can apply its patch or export its embedded BPS.':'两版均需原版欧版 AU2P ROM；各自的 HTML 工具既可打补丁，也可导出内置 BPS。';
  container.replaceChildren(container.querySelector('h2'),p,note);
  for(const link of links){const row=document.createElement('p');row.append(link);container.append(row)}
 }catch(e){console.error('Release manifest:',e)}
})();
