const el=id=>document.getElementById(id), note=t=>el('msg').textContent=t;
async function run(password){
 el('create').disabled=true;
 try{
 const b=window.AstrBotPluginPage;
 const job=async()=>{await b.ready();return password?b.apiPost('ui/create',{password}):b.apiGet('ui/key',{})};
 let d=await Promise.race([job(),new Promise((_,reject)=>setTimeout(reject,15000))]);
 for(let i=0;i<3 && d?.data;i++)d=d.data;
 if(d?.error){note(d.error);return}
 if(typeof d?.public!=='string')throw Error();
 el('setup').hidden=!!d.public;el('show').hidden=!d.public;
 el('pub').value=d.public;el('fp').textContent=d.fingerprint||'';
 note(d.public?'已保存 · 仅展示公钥和指纹':'首次设置 · 无需为每个 Chat 创建密钥');
 }catch{note('请热重载插件并刷新，检查页面接口是否可用。')}
 finally{el('create').disabled=false}
}
const pw=el('pw'),saved=el('saved');
function reset(){saved.checked=false;pw.type='password';el('reveal').textContent='显示口令'}
pw.oninput=()=>{saved.checked=false};
el('random').onclick=()=>{
 reset();pw.value=Array.from(crypto.getRandomValues(new Uint8Array(20)),b=>b.toString(16).padStart(2,'0')).join('');
 note('随机口令已生成，请保存至密码管理器再确认。');
};
el('reveal').onclick=()=>{const show=pw.type==='password';pw.type=show?'text':'password';el('reveal').textContent=show?'隐藏口令':'显示口令';if(show)pw.select()};
el('create').onclick=()=>{
 if(pw.value.trim().length<14||pw.value.length>200)return note('请生成随机口令或输入14–200字符');
 if(!saved.checked)return note('请先保存口令并勾选确认');
 const value=pw.value;pw.value='';reset();return run(value);
};
el('copy').onclick=async()=>{const box=el('pub');box.focus();box.select();try{await navigator.clipboard.writeText(box.value);note('公钥已复制')}catch{note('公钥已选中，请手动复制')}};
run();

async function deps(start=false){
 const btn=el('depInstall'),out=el('depState');btn.disabled=true;
 try{
  const b=window.AstrBotPluginPage;await b.ready();
  let d=await (start?b.apiPost('ui/install',{confirm:'bridge-deps-060'}):b.apiGet('ui/deps',{}));
  for(let i=0;i<3 && d?.data;i++)d=d.data;
  out.textContent=Object.entries(d.available).map(([k,v])=>k+': '+(v?'已检测到':'缺失')).join(' · ')+' — '+d.status;
  if(d.running){setTimeout(()=>deps(),3000);return}
 }catch{out.textContent='状态读取失败，请热重载并刷新页面'}
 btn.disabled=false;
}
el('depInstall').onclick=()=>deps(true);deps();
