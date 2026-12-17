"""Run on a trusted maintenance machine with Git and OpenSSH."""
import argparse
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REMOTE = 'git@github.com:204343414/astrbot_plugin_github_bridge.git'


def git(*args, cwd=ROOT):
    return subprocess.run(['git', *args], cwd=cwd, check=True, text=True,
                          stdout=subprocess.PIPE).stdout.strip()


def publish(remote, commit, cwd=ROOT):
    if not re.fullmatch('[0-9a-f]{40}', commit):
        raise ValueError('Expected full commit SHA')
    ref = 'refs/heads/bridge-' + commit[:12]
    if git('ls-remote', '--refs', remote, ref, cwd=cwd):
        raise ValueError('Branch already exists; stopped')
    git('push', '--no-follow-tags', '--force-with-lease=' + ref + ':',
        remote, commit + ':' + ref, cwd=cwd)
    if git('ls-remote', '--refs', remote, ref, cwd=cwd) != commit + '\t' + ref:
        raise ValueError('Unable to verify remote SHA; inspect before retry')
    return ref


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--confirm', help='full SHA from preview')
    args = parser.parse_args()
    if Path(git('rev-parse','--show-toplevel')).resolve() != ROOT:
        parser.error('Use a dedicated source checkout')
    if git('status','--porcelain'):
        parser.error('Commit or remove pending changes first')
    sha = git('rev-parse','HEAD')
    print(REMOTE, 'bridge-' + sha[:12], sha, sep='\n')
    print(git('show','--stat','--oneline','HEAD'))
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
