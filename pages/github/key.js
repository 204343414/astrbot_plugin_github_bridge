const el=id=>document.getElementById(id), note=t=>el('msg').textContent=t;
let keyData={},adding=false;
let currentSha='',pollId,busy=true;
function refreshRelease(){
 const ready=!!(currentSha && el('keyAccount').value && !adding && !busy && window.isSecureContext);
 el('releasePW').disabled=el('releaseNow').disabled=!ready;
}
el('releaseForm').onsubmit=e=>e.preventDefault();
window.addEventListener('pagehide',()=>{el('releasePW').value=''});
const isPublic=p=>/^(?:SHA256:[A-Za-z0-9+/]{43}=?|ssh-ed25519\s+\S+(?:\s+.*)?)$/i.test(p.trim());
function chooseKey(){
 const second=el('keySlot').value==='secondary';
 const data=second?keyData.secondary:keyData;
 el('releasePW').value='';
 el('setup').hidden=!!data?.public;el('show').hidden=!data?.public;
 el('pub').value=data?.public||'';
 const name=second?'新密钥':'原密钥';
 const label=data?.fingerprint?name+' · 公钥指纹 '+data.fingerprint:'';
 el('keyAccount').value=data?.fingerprint?'GitHub Bridge SSH · '+data.fingerprint.slice(7,19):'';
 refreshRelease();
 el('fp').textContent=label;el('keyHint').textContent=label;
 el('keySteps').hidden=!second;el('secondOption').disabled=!keyData.secondary;
 el('forgot').disabled=!keyData.public;
 el('forgot').hidden=false;el('keySlot').disabled=false;
 el('cancelKey').hidden=el('archiveRow').hidden=el('addInfo').hidden=true;
 el('archiveOK').checked=false;
 note(second?'新密钥已选中，请确认已添加新公钥。':data?.public?'原密钥已选中':'首次设置');
}
el('keySlot').onchange=chooseKey;
el('forgot').onclick=()=>{
 if(adding||!keyData.public)return;
 el('forgot').disabled=el('keySlot').disabled=true;
 el('cancelKey').hidden=false;el('archiveRow').hidden=!keyData.secondary;
 el('archiveOK').checked=false;pw.value='';reset();
 adding=true;refreshRelease();el('addInfo').hidden=false;el('setup').hidden=false;
 el('create').textContent='另建密钥并保留原密钥';el('show').hidden=true;
 if(keyData.secondary){
  el('addInfo').textContent='将归档新密钥 '+keyData.secondary.fingerprint+'，生成后需将新公钥添加到 GitHub。旧授权不会自动撤销。';
  el('create').textContent='归档并生成新密钥';
 }
 el('releasePW').value='';
 el('setup').scrollIntoView({block:'center'});el('pw').focus();
};
el('cancelKey').onclick=()=>{adding=false;pw.value='';reset();chooseKey()};
async function run(password){
 el('cancelKey').disabled=true;
 el('create').disabled=true;
 try{
 const b=window.AstrBotPluginPage;
 const job=async()=>{await b.ready();if(adding&&password)return b.apiPost('ui/run',keyData.secondary?
 {action:'rotate-key',password,saved:true,confirmed:el('archiveOK').checked,previous:keyData.secondary.fingerprint}:
 {action:'add-key',password,saved:true});return password?b.apiPost('ui/create',{password}):b.apiGet('ui/key',{})};
 let d=await Promise.race([job(),new Promise((_,reject)=>setTimeout(reject,15000))]);
 for(let i=0;i<3 && d?.data;i++)d=d.data;
 if(d?.error){note(d.error);return}
 if(typeof d?.public!=='string')throw Error();
 if(adding&&password){keyData.secondary=d;adding=false}
 else keyData=d;
 el('keySlot').value=keyData.secondary?'secondary':'original';chooseKey();
 }catch{note('请热重载插件并刷新，检查页面接口是否可用。')}
 finally{el('cancelKey').disabled=el('create').disabled=false}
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
 if(!window.isSecureContext||isPublic(pw.value))return note('请在本机或 HTTPS 后台设置独立口令，不要填指纹或公钥');
 if(pw.value.trim().length<14||pw.value.length>200)return note('请生成随机口令或输入14–200字符');
 if(adding&&keyData.secondary&&!el('archiveOK').checked)return note('请确认归档当前新密钥');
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

async function maintenance(body){
 clearTimeout(pollId);
 const msg=el('opsNote');
 busy=true;refreshRelease();el('cfCheck').disabled=true;
 try{
  const b=window.AstrBotPluginPage;await b.ready();
  const d=body?await b.apiPost('ui/run',body):await b.apiGet('ui/ops',{});
  if(d.error){msg.textContent=d.error;busy=false;refreshRelease();return}
  if(d.sha!==currentSha){el('releasePW').value=''}
  currentSha=d.sha;
  el('releaseTarget').textContent=d.sha?'main · '+d.sha:'无待发布版本';
  el('cfReady').textContent=d.missing.length?'缺少 '+d.missing.join('、'):'本机配置齐全，点击检查验证连接';
  msg.textContent=d.message;
  if(d.busy){pollId=setTimeout(()=>maintenance(),2000);return}
  el('cfCheck').disabled=!!d.missing.length;busy=false;refreshRelease();
 }catch{msg.textContent='无法读取维护状态，请在本机或 HTTPS 后台刷新核对'}
}
el('cfCheck').onclick=()=>maintenance({action:'status'});
el('releaseNow').onclick=()=>{
 const password=el('releasePW').value;
 if(isPublic(password)){el('releasePW').value='';el('opsNote').textContent='这是公钥或指纹。请填保存的口令，遗失可点「重新换钥」。';return}
 if(el('releaseNow').disabled || !window.isSecureContext || !currentSha || password.length<14){el('opsNote').textContent='请在本机或 HTTPS 后台填入 SSH 密钥口令';return}
 el('releasePW').value='';
 return maintenance({action:'publish',target:'main',sha:currentSha,password,key:el('keySlot').value});
};
maintenance();
