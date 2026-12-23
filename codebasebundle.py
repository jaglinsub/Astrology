
from pathlib import Path
out = []
for p in sorted(Path('.').rglob('*')):
    if p.is_file() and p.suffix in {'.py', '.html', '.css'} and '__pycache__' not in p.parts and not p.name.startswith('kp_report_out'):
        out.append(f'=== FILE: {p} ===\n' + p.read_text(encoding='utf-8', errors='replace') + '\n')
Path('codebase_bundle.txt').write_text('\n'.join(out), encoding='utf-8')
print('Created codebase_bundle.txt with', len(out), 'files')
