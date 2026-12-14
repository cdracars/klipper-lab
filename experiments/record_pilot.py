"""Retain a completed pilot's observations through Nanite's existing Linux CLI."""
import argparse
import json
from pathlib import Path
import subprocess
import sys


def linux(path):
    path = Path(path).resolve().as_posix()
    if not path.startswith('C:/'):
        raise ValueError('This recorded local profile uses the C: mount')
    return '/mnt/c/' + path[3:]


def record(initial, final, receipt=None):
    initial, final = Path(initial).resolve(), Path(final).resolve()
    events = []
    folders = (final,) if receipt else (initial, final)
    for ordinal, folder in enumerate(folders, 1):
        result = json.loads((folder/'result.local.json').read_text(encoding='utf-8'))
        events.append({'stream': 'klipper-pilot', 'id': folder.name,
                       'kind': 'assert', 'key': ['klipper-pilot', folder.name, 'outcome'],
                       'value': json.dumps({'status': result['status'], 'requests': len(result['requests']),
                                            'grades': [row['grade'] for row in result['requests']],
                                            'error': result.get('error')}, sort_keys=True),
                       'source': str(folder/'result.local.json'), 'authority': 'primary',
                       'supersedes': [], 'published': ordinal,
                       'payload': 'Observed runner status. This is not a claim of model expertise.'})
    source = final/'nanite-events.local.json'
    source.write_text(json.dumps(events, indent=2)+'\n', encoding='utf-8')
    base = ['wsl.exe', '-d', 'Ubuntu-26.04', '--cd', '/mnt/c/Users/cdrac/code/nanite',
            '--exec', 'python3', '-B', '-m', 'nanite_memory', '--workspace', linux(initial/'nanite-store')]
    commands = [base+['ingest', linux(source), '--receipt', linux(receipt or initial/'nanite-ack-0.json'),
                     '--ack-out', linux(final/'nanite-ack-1.json')]]
    for event in events:
        commands.append(base+['answer', '--key', json.dumps(event['key']),
                              '--receipt', linux(final/'nanite-ack-1.json')])
    results = []
    for command in commands:
        done = subprocess.run(command, capture_output=True, text=True, timeout=25)
        results.append({'command': command, 'returncode': done.returncode,
                        'stdout': done.stdout, 'stderr': done.stderr})
        if done.returncode:
            break
    (final/'nanite-results.local.json').write_text(json.dumps(results, indent=2)+'\n', encoding='utf-8')
    ok = len(results) == len(folders)+1 and all(row['returncode'] == 0 for row in results)
    if ok:
        ok = all(json.loads(row['stdout']).get('status') == 'confirmed' for row in results[1:])
    print(json.dumps({'nanite_ingest_and_recall': ok, 'commands': len(results)}))
    return 0 if ok else 2


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('initial')
    parser.add_argument('final')
    parser.add_argument('--receipt', type=Path, help='Append only FINAL using the current external receipt')
    args = parser.parse_args()
    sys.exit(record(args.initial, args.final, args.receipt))
