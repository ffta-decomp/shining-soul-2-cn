"""Validate and assemble the public AU2P/Plus static website."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
FILES = ('assets/plus/training-0.png', 'assets/plus/training-1.png', 'plus.html', 'plus.css', 'assets/plus/warehouse.png', 'assets/plus/stack-quantity.png', 'assets/plus/status.png', 'assets/plus/dialogue.png', 'assets/plus/tavern-return.png', 'index.html', 'style.css', 'calculator.html', 'calculator.js', 'calculator.css', 'calculator.wasm', 'calculator-data.json', 'site-settings.js', 'enemy-stats.html', 'enemy-stats.js', 'enemy-stats.json', 'enemy-stats.csv', 'src/calculator.c')


def build(output):
    source = ROOT / 'site'
    output = output.resolve()
    if not output.is_relative_to(ROOT / 'build'):
        raise SystemExit('Output must be inside this repository build/ directory')
    expected = set(FILES)
    actual = {p.relative_to(source).as_posix() for p in source.rglob('*') if p.is_file()}
    if actual != expected:
        raise SystemExit(f'Unexpected public payload: extra={actual-expected}, missing={expected-actual}')
    for name in FILES:
        p = source / name
        if p.suffix in {'.html', '.js', '.css', '.json', '.csv', '.c'}:
            content = p.read_text()
            if re.search(r'/Users/|battle-arts\.json|weapon-b\.html|enemy-windup\.html|光暗之魂|Light and Dark Soul|\bMod\b|chatgpt\.site', content):
                raise SystemExit(f'Public content boundary violation: {name}')
            if p.suffix == '.html':
                for target in re.findall(r'(?:href|src)="([^"]+)"', content):
                    url = urlsplit(target)
                    if url.scheme or url.netloc or not url.path:
                        continue
                    local = (p.parent / url.path).resolve()
                    if not local.is_relative_to(source.resolve()) or not local.is_file():
                        raise SystemExit(f'Broken local link: {name} -> {target}')
    data = json.loads((source / 'calculator-data.json').read_text())
    actual_hash = hashlib.sha256((source / 'calculator.wasm').read_bytes()).hexdigest()
    if data['wasm_sha256'] != actual_hash:
        raise SystemExit('Calculator WASM fingerprint mismatch')
    for name in FILES:
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / name, target)
    (output / '.nojekyll').touch()
    print(json.dumps({'output': str(output), 'files': len(FILES), 'wasm_sha256': actual_hash}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'build/site')
    build(parser.parse_args().output)
