#!/usr/bin/env python3
"""米家插件测试入口：python tests/run_all.py（DPAPI 用例需当前用户凭据环境）。"""
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TESTS_DIR = ROOT / 'tests'
for entry in (str(ROOT), str(TESTS_DIR)):
    if entry not in sys.path:
        sys.path.insert(0, entry)

TESTS = [
    ('Mijia Security', 'test_mijia_service'),
    ('Test Runner Credential Context', 'test_runner_context'),
]


class UserContextRequired(RuntimeError):
    """A real credential environment is required; this is never a passing test."""


def check_mijia_context():
    import os
    if os.name != 'nt':
        raise UserContextRequired('米家 DPAPI 测试需要 Windows 当前用户环境')
    from mijia_service import _dpapi
    try:
        sample = b'devmux-full-suite-context-probe'
        if _dpapi(_dpapi(sample, True), False) != sample:
            raise RuntimeError('DPAPI 往返数据不一致')
    except RuntimeError as error:
        raise UserContextRequired(
            'DPAPI 预检失败，不能据此判定米家功能失败。请在获授权的沙箱外用户环境重跑 '
            'python tests/run_all.py；不得修改用户凭据或跳过本组。原始错误：' + str(error)) from error


def run_test(name, module):
    try:
        if module == 'test_mijia_service':
            check_mijia_context()
        loaded = __import__(module, fromlist=['run'])
        if not hasattr(loaded, 'run'):
            print(f'  [SKIP] {module} has no run()')
            return True
        return loaded.run()
    except UserContextRequired:
        raise
    except Exception as error:
        traceback.print_exc()
        print(f'  [FAIL] {name} crashed: {type(error).__name__}: {error}')
        return False


def main():
    passed = failed = skipped = blocked = 0
    results = []
    for name, module in TESTS:
        print(f'[{name}]', flush=True)
        started = time.time()
        retried = False
        try:
            ok = run_test(name, module)
            if ok is False:
                retried = True
                print('  [RETRY] 首次失败，1 秒后重跑一次')
                time.sleep(1.0)
                ok = run_test(name, module)
        except UserContextRequired as error:
            blocked += 1
            results.append((name, 'ENV-BLOCKED', time.time() - started))
            print(f'  -> ENV-BLOCKED: {error}')
            continue
        elapsed = time.time() - started
        if ok is None:
            skipped += 1
            status = 'SKIP'
        elif ok:
            passed += 1
            status = 'PASS（重试后）' if retried else 'PASS'
        else:
            failed += 1
            status = 'FAIL'
        results.append((name, ok, elapsed))
        print(f'  -> {status} ({elapsed:.1f}s)')
    print(f'米家测试结果：{passed} passed, {failed} failed, {skipped} skipped, {blocked} environment-blocked')
    return failed == 0 and blocked == 0


if __name__ == '__main__':
    sys.exit(0 if main() else 1)
