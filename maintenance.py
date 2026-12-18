"""Dashboard maintenance operations. No user-supplied command or remote URL."""
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
from pathlib import Path


def tool(root, name):
    path = root / 'bin' / name
    if path.is_file() and os.access(path, os.X_OK):
        return str(path.resolve())
    return shutil.which(name)


def host(root):
    path = root / 'access-target.json'
    if path.is_symlink() or not path.is_file():
        return None
    cfg = json.loads(path.read_text())
    domain, user = cfg['host'], cfg['user']
    if not re.fullmatch(r'[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)+',domain):
        raise ValueError('host')
    if not re.fullmatch('[a-z_][a-z0-9_-]{0,31}',user):
        raise ValueError('user')
    return domain, user


def missing(root):
    result=[]
    for name in ('ssh','cloudflared'):
        if not tool(root,name):
            result.append(name)
    if not host(root):
        result.append('SSH 目标配置')
    known=root/'server_known_hosts'
    if known.is_symlink() or not known.is_file() or not known.stat().st_size:
        result.append('服务器主机公钥')
    identity=root/'server_identity'
    if identity.is_symlink() or not identity.is_file() or identity.stat().st_mode & 0o077:
        result.append('服务器专用 SSH 身份')
    if not all(os.environ.get(k) for k in ('TUNNEL_SERVICE_TOKEN_ID','TUNNEL_SERVICE_TOKEN_SECRET')):
        result.append('Cloudflare Access 服务授权')
    return result


def server_status(root):
    required=missing(root)
    if required:
        return '未连接，还缺 ' + '、'.join(required)
    domain,user=host(root)
    cloud=tool(root,'cloudflared')
    if not re.fullmatch(r'/[a-zA-Z0-9_./-]+',cloud):
        return '客户端路径不支持'
    cmd=[tool(root,'ssh'),'-F','/dev/null','-T','-o','BatchMode=yes','-o','IdentityAgent=none',
         '-o','IdentitiesOnly=yes','-i',str(root/'server_identity'),'-o','StrictHostKeyChecking=yes',
         '-o','UserKnownHostsFile='+str(root/'server_known_hosts'),'-o','GlobalKnownHostsFile=/dev/null',
         '-o','ForwardAgent=no','-o','ClearAllForwardings=yes','-o','ConnectTimeout=10',
         '-o','ProxyCommand='+cloud+' access ssh --hostname '+domain,
         user+'@'+domain,'LC_ALL=C uptime && LC_ALL=C df -Pk /']
    with tempfile.TemporaryDirectory() as home:
        env={'HOME':home,'PATH':'/usr/bin:/bin','LC_ALL':'C'}
        for k in ('TUNNEL_SERVICE_TOKEN_ID','TUNNEL_SERVICE_TOKEN_SECRET'):
            env[k]=os.environ[k]
        with subprocess.Popen(cmd,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                              env=env,start_new_session=True) as proc:
            try:
                out,_=proc.communicate(timeout=18)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(proc.pid,signal.SIGKILL)
                except ProcessLookupError:
                    pass
                proc.communicate()
                return '连接超时，检查 Access 与 SSH 配置'
            if proc.returncode:
                return '连接失败，请检查主机公钥、SSH 授权与 Access 策略'
    return out[:1500].decode('utf-8','replace')


def release_info(root):
    path=root/'release.sha'
    if not path.is_file() or path.is_symlink():
        return ''
    sha=path.read_text().strip()
    return sha if re.fullmatch('[0-9a-f]{40}',sha) else ''


def release(root, sha, password, slot='original'):
    from .publish import signing_agent, unlock, REMOTE
    if not sha or sha != release_info(root):
        return '发布版本不一致，刷新后重试'
    if slot not in ('original','secondary'):
        return '密钥选择无效'
    path=root/('bridge-secondary.json' if slot=='secondary' else 'bridge-ed25519.json')
    if path.is_symlink() or not path.is_file() or path.stat().st_mode & 0o077:
        return 'GitHub 密钥未就绪'
    try:
        key=unlock(json.loads(path.read_text('ascii')),password.encode())
    except (ValueError,TypeError):
        return '解锁失败，请检查本机密钥口令'
    ref='refs/heads/main'
    tools=root/'bin'
    if not all((tools/n).is_file() for n in ('ssh','ssh-agent','ssh-add')):
        return '缺少本机签名工具'
    if not (root/'github_known_hosts').is_file() or not (root/'release.bundle').is_file():
        return '缺少发布包或 GitHub 主机公钥'
    import shlex
    with tempfile.TemporaryDirectory() as tmp:
        env={'PATH':'/usr/bin:/bin','HOME':tmp,'GIT_CONFIG_NOSYSTEM':'1','GIT_TERMINAL_PROMPT':'0','LC_ALL':'C'}
        def git(*args):
            return subprocess.run(['/usr/bin/git','-c','core.hooksPath=/dev/null',*args],cwd=tmp,env=env,
                                  check=True,timeout=30,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True).stdout.strip()
        git('init','--bare','-q')
        git('fetch','--no-tags',str(root/'release.bundle'),'refs/heads/bridge-release')
        if git('rev-parse','FETCH_HEAD')!=sha:
            return '发布包校验失败'
        with signing_agent(key,tools) as sock:
            env['SSH_AUTH_SOCK']=sock
            env['GIT_SSH_COMMAND']=shlex.join([str(tools/'ssh'),'-F','/dev/null','-o','IdentityFile=none',
                '-o','BatchMode=yes','-o','ConnectTimeout=10','-o','ForwardAgent=no','-o','StrictHostKeyChecking=yes',
                '-o','HostKeyAlgorithms=ssh-ed25519','-o','GlobalKnownHostsFile=/dev/null',
                '-o','UserKnownHostsFile='+str(root/'github_known_hosts')])
            expected=sha+'\t'+ref
            existing=git('ls-remote','--refs',REMOTE,ref)
            if not existing:
                return '未找到 main，已停止'
            if existing!=expected:
                try:
                    git('merge-base','--is-ancestor',existing.split()[0],sha)
                except subprocess.CalledProcessError:
                    return '远端 main 有本地未包含的提交，请先同步；未覆盖'
                git('push','--no-follow-tags',REMOTE,sha+':'+ref)
            if git('ls-remote','--refs',REMOTE,ref)!=expected:
                return '未确认发布结果，请在 GitHub 核对'
    return '已核对 main： https://github.com/204343414/astrbot_plugin_github_bridge/commit/'+sha
