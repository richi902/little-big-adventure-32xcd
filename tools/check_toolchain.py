#!/usr/bin/env python3
"""Report availability without installing or modifying the host toolchain."""
import json
import platform
import shutil
import subprocess

tools = ['python3', 'git', 'make', 'cmake', 'ninja', 'clang', 'm68k-elf-gcc',
         'sh-elf-gcc', 'z80asm', 'vasmm68k_mot', 'xorriso', 'mkisofs']
report = {'machine': platform.machine(), 'system': platform.system(), 'tools': {}}
for tool in tools:
    path = shutil.which(tool)
    item = {'path': path}
    if path:
        try:
            result = subprocess.run([path, '--version'], text=True, capture_output=True, timeout=5)
            item['version_line'] = (result.stdout or result.stderr).splitlines()[0]
        except (OSError, subprocess.TimeoutExpired, IndexError):
            item['version_line'] = 'version probe unavailable'
    report['tools'][tool] = item
print(json.dumps(report, indent=2, sort_keys=True))
