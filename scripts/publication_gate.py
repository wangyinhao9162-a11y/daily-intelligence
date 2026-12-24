"""Fail-closed allowlisted artifact transfer and credential checks; never log matches."""
import argparse
import base64
import os
from pathlib import Path
import re
import shutil
from urllib.parse import quote

SECRET_NAMES = ('OPENAI_API_KEY', 'DEEPSEEK_API_KEY', 'GEMINI_API_KEY')
PATTERNS = (re.compile(rb'(?<![A-Za-z0-9_-])sk-[A-Za-z0-9_-]{20,}'),
            re.compile(rb'AIza[A-Za-z0-9_-]{35}'),
            re.compile(rb'gh[pousr]_[A-Za-z0-9_]{30,}'),
            re.compile(rb'github_pat_[A-Za-z0-9_]{30,}'),
            re.compile(rb'-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----'))


def paths(edition):
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', edition):
        raise ValueError('Invalid edition')
    return ('index.html', 'reports/index.html', 'reports/workbench.json', 'data/intelligence.db',
            *(f'reports/{edition}/{name}' for name in ('index.html','report.json','report.md','sources.json')))


def credentials():
    out = set()
    for name in SECRET_NAMES:
        value = os.environ.get(name, '').strip()
        if value:
            raw = value.encode()
            out.update((raw, raw.decode().encode('utf-16-le'), raw.decode().encode('utf-16-be'),
                        base64.b64encode(raw), base64.urlsafe_b64encode(raw), quote(value, safe='').encode()))
    return out


def safe_file(root, relative):
    path = root / relative
    if any(p.is_symlink() for p in (path, *path.parents) if p == root or root in p.parents) or not path.is_file():
        raise ValueError('Missing, non-regular, or symlinked publication file: ' + relative)
    return path


def validate(root, edition, *, exact=False):
    expected = paths(edition)
    if exact:
        actual = {p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file() or p.is_symlink()}
        if actual != set(expected):
            raise ValueError('Unexpected artifact contents')
    values = credentials()
    for relative in expected:
        data = safe_file(root, relative).read_bytes()
        if any(value in data for value in values) or any(pattern.search(data) for pattern in PATTERNS):
            raise ValueError('Credential scan blocked publication: ' + relative)


def transfer(source, destination, edition, *, exact=False):
    validate(source, edition, exact=exact)
    for relative in paths(edition):
        target = destination / relative
        if any(p.is_symlink() for p in (target, *target.parents) if p == destination or destination in p.parents):
            raise ValueError('Symlinked destination')
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / relative, target)
    validate(destination, edition, exact=not exact)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=('stage','restore','scan'))
    parser.add_argument('edition')
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path, nargs='?')
    args = parser.parse_args()
    try:
        if args.mode == 'scan':
            validate(args.source, args.edition)
        else:
            transfer(args.source, args.destination, args.edition, exact=args.mode == 'restore')
    except (ValueError, OSError) as exc:
        raise SystemExit(str(exc) if isinstance(exc, ValueError) else 'Publication gate I/O failure') from None
    print('Publication credential gate passed')


if __name__ == '__main__':
    main()
