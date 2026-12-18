"""Run on a trusted maintenance machine with Git and OpenSSH."""
import argparse
import base64
import getpass
import hashlib
import json
import os
import sys
import tempfile
import time
from contextlib import contextmanager
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REMOTE = 'git@github.com:204343414/astrbot_plugin_github_bridge.git'


def git(*args, cwd=ROOT):
    return subprocess.run(['git', *args], cwd=cwd, check=True, text=True,
                          stdout=subprocess.PIPE, timeout=45).stdout.strip()


def publish(remote, commit, cwd=ROOT):
    if not re.fullmatch('[0-9a-f]{40}', commit):
        raise ValueError('Expected full commit SHA')
    ref = 'refs/heads/main'
    current = git('ls-remote', '--refs', remote, ref, cwd=cwd)
    if not current:
        raise ValueError('Missing main; stopped')
    if current.split()[0] != commit:
        git('merge-base','--is-ancestor',current.split()[0],commit,cwd=cwd)
        git('push','--no-follow-tags',remote,commit+':'+ref,cwd=cwd)
    if git('ls-remote', '--refs', remote, ref, cwd=cwd) != commit + '\t' + ref:
        raise ValueError('Unable to verify remote SHA; inspect before retry')
    return ref


DATA = Path('/AstrBot/data/plugin_data/astrbot_plugin_github_bridge')


@contextmanager
def signing_agent(key, tools):
    from cryptography.hazmat.primitives import serialization as ser
    with tempfile.TemporaryDirectory() as tmp:
        sock = str(Path(tmp) / 'agent.sock')
        env = {'PATH':'/usr/bin:/bin', 'SSH_AUTH_SOCK':sock, 'LC_ALL':'C'}
        agent = subprocess.Popen([tools/'ssh-agent', '-D', '-a', sock],
                                 env=env, stdout=subprocess.DEVNULL)
        try:
            for _ in range(100):
                if Path(sock).is_socket():
                    break
                if agent.poll() is not None:
                    raise RuntimeError('SSH agent failed')
                time.sleep(0.02)
            subprocess.run([tools/'ssh-add', '-q', '-t', '120', '-'], env=env,
                           input=key.private_bytes(ser.Encoding.PEM, ser.PrivateFormat.OpenSSH,
                                                   ser.NoEncryption()), check=True, timeout=5)
            yield sock
        finally:
            if agent.poll() is None:
                agent.terminate()
            try:
                agent.wait(timeout=3)
            except subprocess.TimeoutExpired:
                agent.kill()
                agent.wait()


def unlock(record, password):
    from cryptography.hazmat.primitives import serialization as ser
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    key = ser.load_pem_private_key(record['encrypted'].encode('ascii'),password)
    if not isinstance(key, Ed25519PrivateKey) or key.public_key().public_bytes(
            ser.Encoding.OpenSSH, ser.PublicFormat.OpenSSH).decode() != record['public']:
        raise ValueError('Key mismatch')
    return key


def local_release(sha):
    if not sys.stdin.isatty() or not sys.stderr.isatty():
        raise SystemExit('Requires a trusted interactive terminal')
    path = DATA/'bridge-ed25519.json'
    if path.is_symlink() or not path.is_file() or path.stat().st_mode & 0o077:
        raise SystemExit('Missing or unsafe key file')
    record=json.loads(path.read_text('ascii'))
    fp=hashlib.sha256(base64.b64decode(record['public'].split()[1])).digest()
    print('SSH fingerprint SHA256:'+base64.b64encode(fp).decode().rstrip('='))
    if input('Review the destination and files above. Type PUSH to update main: ')!='PUSH':
        raise SystemExit('Cancelled')
    try:
        key=unlock(record,getpass.getpass('Local SSH key passphrase: ').encode())
    except (ValueError, TypeError):
        raise SystemExit('Unlock failed or public key does not match') from None
    with signing_agent(key,DATA/'bin') as sock:
        os.environ['SSH_AUTH_SOCK']=sock
        os.environ['GIT_SSH_COMMAND']=(str(DATA/'bin/ssh')+' -F /dev/null -o BatchMode=yes '
            '-o IdentityFile=none -o ForwardAgent=no -o ConnectTimeout=10 '
            '-o StrictHostKeyChecking=yes -o HostKeyAlgorithms=ssh-ed25519 '
            '-o GlobalKnownHostsFile=/dev/null -o UserKnownHostsFile='+str(DATA/'github_known_hosts'))
        print('Verified:',publish(REMOTE,sha))
    print('https://github.com/204343414/astrbot_plugin_github_bridge/commit/'+sha)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--confirm', help='full SHA from preview')
    parser.add_argument('--local-release', action='store_true', help='Interactive release inside AstrBot')
    args = parser.parse_args()
    if Path(git('rev-parse','--show-toplevel')).resolve() != ROOT:
        parser.error('Use a dedicated source checkout')
    if git('status','--porcelain'):
        parser.error('Commit or remove pending changes first')
    sha = git('rev-parse','HEAD')
    print(REMOTE, 'main', sha, sep='\n')
    print(git('show','--stat','--oneline','HEAD'))
    if args.local_release:
        if git('ls-remote','--get-url',REMOTE) != REMOTE:
            parser.error('Git URL rewrite detected')
        print(git('diff','--stat','origin/main',sha))
        return local_release(sha)
    if not args.confirm:
        return
    if args.confirm != sha:
        parser.error('HEAD differs from confirmed SHA')
    if not shutil.which('ssh'):
        parser.error('OpenSSH client missing; use an SSH-enabled maintenance machine')
    if git('ls-remote','--get-url',REMOTE) != REMOTE:
        parser.error('Git URL rewrite detected')
    print('Verified:', publish(REMOTE,sha))


if __name__ == '__main__':
    main()
