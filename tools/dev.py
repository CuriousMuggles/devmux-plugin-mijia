"""单仓开发与 CI：按 devmux.json 自动拉取主仓依赖到 .deps/DevMux。

用法：
  python tools/dev.py bootstrap   # 仅拉取主仓依赖
  python tools/dev.py check       # 使用主仓 plugin_dev.py 校验插件
  python tools/dev.py pack        # 生成 dist/<插件ID>.dmp
  python tools/dev.py test        # 运行插件测试
  python tools/dev.py ci          # check + pack + test
环境变量：
  DEVMUX_MAIN_ROOT     复用指定主仓目录（跨仓工作区或本地联调）
  DEVMUX_HOST_REVISION 覆盖 devmux.json 的主仓 revision（默认 master）
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEPS = ROOT / '.deps'
CONFIG = json.loads((ROOT / 'devmux.json').read_text(encoding='utf-8'))
MANIFEST = json.loads((ROOT / 'manifest.json').read_text(encoding='utf-8-sig'))
IDENTIFIER = MANIFEST['id']


def _git(cwd, *args, retries=4):
    command = ['git', *args]
    last = ''
    for attempt in range(retries):
        result = subprocess.run(command, cwd=cwd, text=True, encoding='utf-8', capture_output=True)
        if result.returncode == 0:
            return result.stdout.strip()
        last = (result.stderr or result.stdout).strip()
        if attempt + 1 < retries:
            time.sleep(1 + attempt)
    raise RuntimeError('git ' + ' '.join(args) + ' 失败: ' + last)


def host_root():
    override = os.environ.get('DEVMUX_MAIN_ROOT', '').strip()
    if override and (Path(override) / 'plugin_dev.py').is_file():
        return Path(override).resolve()
    host = CONFIG['host']
    url = host['url']
    revision = os.environ.get('DEVMUX_HOST_REVISION') or host.get('revision') or 'master'
    target = DEPS / 'DevMux'
    if not (target / '.git').exists():
        target.mkdir(parents=True, exist_ok=True)
        _git(target, 'init', '-q')
    remotes = _git(target, 'remote').splitlines()
    if 'origin' in remotes:
        _git(target, 'remote', 'set-url', 'origin', url)
    else:
        _git(target, 'remote', 'add', 'origin', url)
    try:
        head = _git(target, 'rev-parse', 'HEAD')
    except RuntimeError:
        head = ''
    try:
        resolved = _git(target, 'rev-parse', f'{revision}^{{commit}}')
    except RuntimeError:
        resolved = ''
    if not resolved or head != resolved:
        try:
            _git(target, 'fetch', '--quiet', 'origin', revision)
        except RuntimeError:
            _git(target, 'fetch', '--quiet', 'origin', '+refs/heads/*:refs/remotes/origin/*',
                 '+refs/tags/*:refs/tags/*')
            _git(target, 'fetch', '--quiet', 'origin', revision)
        _git(target, 'checkout', '--quiet', '--detach', revision)
    return target.resolve()


def call(command, cwd=ROOT, env=None):
    return subprocess.call(command, cwd=cwd, env=env)


def cmd_bootstrap():
    print('主仓依赖: ' + str(host_root()))
    return 0


def cmd_check():
    return call([sys.executable, str(host_root() / 'plugin_dev.py'), 'check', str(ROOT)])


def cmd_pack(output=None):
    target = Path(output) if output else ROOT / 'dist' / (IDENTIFIER + '.dmp')
    target.parent.mkdir(parents=True, exist_ok=True)
    return call([sys.executable, str(host_root() / 'plugin_dev.py'), 'pack', str(ROOT), str(target)])


def cmd_test():
    entry = ROOT / 'tests' / 'run_all.py'
    if not entry.is_file():
        print('缺少 tests/run_all.py', file=sys.stderr)
        return 1
    env = {**os.environ, 'DEVMUX_MAIN_ROOT': str(host_root()), 'DEVMUX_PLUGINS_ROOT': str(ROOT.parent),
           'PYTHONIOENCODING': 'utf-8', 'PYTHONUTF8': '1'}
    return call([sys.executable, str(entry)], cwd=ROOT, env=env)


def cmd_ci():
    for label, action in (('check', cmd_check), ('pack', cmd_pack), ('test', cmd_test)):
        code = action()
        if code:
            print(f'{label} 失败（退出码 {code}）', file=sys.stderr)
            return code
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['bootstrap', 'check', 'pack', 'test', 'ci'])
    parser.add_argument('--output', default=None)
    args = parser.parse_args()
    if args.command == 'bootstrap':
        return cmd_bootstrap()
    if args.command == 'check':
        return cmd_check()
    if args.command == 'pack':
        return cmd_pack(args.output)
    if args.command == 'test':
        return cmd_test()
    return cmd_ci()


if __name__ == '__main__':
    sys.exit(main() or 0)
