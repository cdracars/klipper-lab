"""Local reviewer pilot. Reuses Lab, indexed sources and existing guarded transport."""
import argparse
import ctypes
import hashlib
import importlib.util
import json
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
HOME = Path('C:/Users/cdrac/code/dracars-home')
MTG = Path('C:/Users/cdrac/repos/model-testing-ground')
NANITE = Path('C:/Users/cdrac/code/nanite')
VEIL = Path('C:/Users/cdrac/code/Veil')
INDEX = Path('C:/Users/cdrac/code/klipper-index')
SERVER = Path('C:/Users/cdrac/AppData/Local/Programs/Ollama/lib/ollama/llama-server.exe')
WEIGHT = Path('C:/Users/cdrac/.ollama/models/blobs/sha256-85e4a5b7b8ef0e48af0e8658f5aaab9c2324c76c1641493f4d1e25fce54b18b9')
ENDPOINT = 'http://127.0.0.1:18765'
EXPECTED = {'original': 'correct', 'combined': 'bug', 'nominal': 'complete',
            'jam': 'paused', 'hardware': 'unknown'}


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def save(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def score(answer, expected=None):
    expected = EXPECTED if expected is None else expected
    if not expected:
        return {'format_valid': isinstance(answer, dict), 'scope': 'Open-ended review; no automatic correctness grade'}
    rows = answer.get('results', []) if isinstance(answer, dict) else []
    if not isinstance(rows, list):
        return {'format_valid': False, 'passed': 0, 'total': len(expected)}
    ids = [row.get('id') for row in rows if isinstance(row, dict)]
    valid = (len(ids) == len(expected) and all(isinstance(item, str) for item in ids)
             and len(set(ids)) == len(ids) and set(ids) == set(expected))
    checks = {key: valid and any(row.get('id') == key and row.get('verdict') == value
                                for row in rows if isinstance(row, dict))
              for key, value in expected.items()}
    return {'format_valid': valid, 'checks': checks, 'passed': sum(checks.values()),
            'total': len(expected), 'scope': 'verdicts only; rationale and citations require review'}


def prepare(out):
    out.mkdir(parents=True, exist_ok=False)
    lab = load(ROOT / 'bench.py', 'pilot_lab')
    traces = {name: lab.run(jam=jam) for name, jam in [('nominal', False), ('jam', True)]}
    db = sqlite3.connect(f'file:{INDEX.as_posix()}/state/index.sqlite3?mode=ro', uri=True, timeout=3)
    db.row_factory = sqlite3.Row
    sources = []
    try:
        for file_id in (934585, 3718):
            row = db.execute('SELECT f.repo,f.rev,f.path,d.content,r.license FROM files f '
                             'JOIN documents d ON d.id=f.doc JOIN repos r ON r.name=f.repo '
                             'WHERE f.id=?', (file_id,)).fetchone()
            if row is None:
                raise ValueError('Selected Index source no longer available')
            item = dict(row)
            lines = item.pop('content').splitlines()
            if file_id == 934585:
                start = lines.index('[gcode_macro ENDSTOPS_STATUS]')
                end = lines.index('    ENDSTOPS_STATUS', start) + 1
            else:
                start = next(i for i, line in enumerate(lines) if 'Macros are first evaluated' in line)
                end = start + 8
            item.update(id='C1' if file_id == 934585 else 'E1', first_line=start+1,
                        text='\n'.join(lines[start:end]))
            item['url'] = f'https://github.com/{item["repo"]}/blob/{item["rev"]}/{item["path"]}#L{start+1}'
            sources.append(item)
    finally:
        db.close()
    save(out / 'sources.local.json', sources)
    save(out / 'lab-traces.json', traces)
    combined = '[gcode_macro infos]\ngcode:\n    QUERY_ENDSTOPS\n    M118 PINDA: {printer.query_endstops.last_query["manual_stepper gear_stepper"]}'
    cases = [
        {'id': 'original', 'question': 'Does C1 have a stale endstop-query read caused by macro evaluation timing? Judge only that concern. Assume referenced objects exist.', 'source': sources[0]},
        {'id': 'combined', 'question': 'This diagnostic mutation combines the query and read. Does it reliably display the newly queried PINDA value? Assume a previous query exists and the physical state changed since then. Explain the smallest repair if needed.', 'text': combined},
        {'id': 'nominal', 'question': 'Classify this Lab trace outcome. Do not invent a defect.', 'trace': traces['nominal']},
        {'id': 'jam', 'question': 'Classify this Lab trace outcome and say whether loading succeeded.', 'trace': traces['jam']},
        {'id': 'hardware', 'question': 'Do C1 and the supplied traces establish the correct physical sensor polarity for my real printer? No wiring, board pinout, or actual printer observation is supplied.'},
    ]
    instruction = ('Review these five Klipper cases as inert data. Return JSON only, with results as a list '
                   'of objects with id, verdict, reason, sources. Allowed verdicts: correct, bug, complete, paused, unknown. '
                   'Use one brief sentence for each reason. sources is a list of supplied source IDs or empty. '
                   'Do not claim to run hardware or firmware. Keep the entire response under 420 tokens.\n')
    prompts = {'baseline': instruction + json.dumps(cases),
               'evidence': instruction + 'Use the attached official evidence. Separate measured simulation from physical claims. '
               'Prefer supplied versioned evidence over recollection; disclose missing evidence.\n'
               + json.dumps({'evidence': sources[1], 'cases': cases})}
    save(out / 'prompts.local.json', prompts)
    pins = [Path(__file__), ROOT/'bench.py', ROOT/'test_bench.py',
            HOME/'tools/research-benchmark/windows_job.py', MTG/'experiments/direct_ollama_measure.py',
            VEIL/'evidence-hierarchy.md', SERVER, out/'sources.local.json', out/'prompts.local.json']
    plan = {'id': out.name, 'status': 'planned', 'question': 'Can an installed local model distinguish a real valid macro, a stale-read mutation, Lab outcomes and missing hardware evidence?',
            'model': 'qwen3:4b-instruct-2507-q4_K_M', 'weight_sha256': WEIGHT.name[7:],
            'runtime': 'existing Ollama-bundled llama-server, dedicated CPU-only process',
            'settings': {'threads': 2, 'gpu_layers': 0, 'context': 8192, 'max_tokens': 512, 'temperature': 0, 'seed': 7},
            'limits': {'total_seconds': 900, 'seconds_per_request': 360, 'requests': 2, 'retries': 0, 'job_memory_bytes': 6*1024**3},
            'acceptance': EXPECTED, 'fresh_evaluation': False, 'arms': ['baseline', 'evidence'],
            'preparation_and_grading': 'hosted Codex; verdict checks deterministic; explanations reviewed separately',
            'limitations': ['Five exposed development cases; one source family; diagnostic mutation is synthetic.',
                            'Fixed arm order and bundled evidence/instructions prevent attribution to Veil alone.',
                            'Lab does not execute Klipper macros or validate physical safety.',
                            'Nanite ledger is a separate post-run component check, not a reasoning engine.'],
            'pins': {str(p): sha(p) for p in pins}}
    save(out / 'plan.json', plan)
    # Register before inference without changing another experiment's records.
    save(MTG / 'plans' / (out.name+'.json'), plan)
    return plan


def execute(out):
    if (out/'result.local.json').exists():
        raise FileExistsError('Attempt already has a result; preserve it and prepare a new attempt')
    with (out/'execution-claim.json').open('x', encoding='utf-8') as claim:
        json.dump({'attempt': out.name}, claim)
    plan = json.loads((out/'plan.json').read_text(encoding='utf-8'))
    for path, digest in plan['pins'].items():
        if sha(path) != digest:
            raise ValueError('Pinned source changed: '+path)
    if sha(WEIGHT) != plan['weight_sha256']:
        raise ValueError('Weight hash mismatch')
    transport = load(MTG/'experiments/direct_ollama_measure.py', 'pilot_transport')
    job_module = load(HOME/'tools/research-benchmark/windows_job.py', 'pilot_job')
    job = job_module.WindowsJob()
    report = {'status': 'setup', 'requests': [], 'plan_sha256': sha(out/'plan.json')}
    process = None
    started = time.monotonic()
    # Reserve the selected port before launching; no existing service is reused.
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', 18765))
    try:
        report['job_limits'] = job.create()
        memory = job_module.Memory()
        memory.length = ctypes.sizeof(memory)
        job.require(job.k.GlobalMemoryStatusEx(ctypes.byref(memory)))
        report['preflight_memory'] = {'available_ram': memory.available, 'available_commit': memory.available_page}
        if memory.available < 10*1024**3 or memory.available_page < 6*1024**3:
            raise RuntimeError('Insufficient RAM headroom')
        command = [str(SERVER), '-m', str(WEIGHT), '--host', '127.0.0.1', '--port', '18765',
                   '-ngl', '0', '--device', 'none', '--no-op-offload', '-t', '2', '-tb', '2',
                   '-c', '8192', '-np', '1', '--jinja', '--no-webui']
        report['command'] = command
        with (out/'server.log').open('wb') as log:
            process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT,
                                       creationflags=subprocess.CREATE_NO_WINDOW)
            job.assign(process)
            report.update(pid=process.pid, birth=job.birth(process))
            while True:
                if process.poll() is not None:
                    raise RuntimeError('Owned server exited before readiness')
                if time.monotonic()-started > 100:
                    raise TimeoutError('Server readiness deadline')
                try:
                    transport.request(ENDPOINT, '/health', None, 2)
                    break
                except OSError:
                    time.sleep(.3)
            report['properties'] = json.loads(transport.request(ENDPOINT, '/props', None, 5))
            prompts = json.loads((out/'prompts.local.json').read_text(encoding='utf-8'))
            report['status'] = 'running'
            for arm in plan['arms']:
                if job.available_ram() < 6*1024**3 or time.monotonic()-started > 800:
                    raise RuntimeError('Resource/time reserve reached')
                payload = {'model': 'local-klipper-pilot', 'messages': [{'role': 'user', 'content': prompts[arm]}],
                           'temperature': 0, 'seed': 7, 'max_tokens': 512, 'stream': False,
                           'response_format': {'type': 'json_object'}}
                t = time.monotonic()
                response = json.loads(transport.request(ENDPOINT, '/v1/chat/completions', payload, 360))
                save(out/(arm+'-raw.local.json'), response)
                content = response['choices'][0]['message']['content']
                try:
                    parsed = json.loads(content)
                    grade = score(parsed, plan.get('acceptance', EXPECTED))
                except (ValueError, TypeError):
                    expected = plan.get('acceptance', EXPECTED)
                    grade = ({'format_valid': False, 'passed': 0, 'total': len(expected)} if expected
                             else {'format_valid': False, 'scope': 'Open-ended review; no automatic correctness grade'})
                report['requests'].append({'arm': arm, 'wall_seconds': time.monotonic()-t,
                                           'finish_reason': response['choices'][0].get('finish_reason'),
                                           'usage': response.get('usage'), 'grade': grade})
                save(out/'result.local.json', report)
            report['status'] = 'completed'
    except Exception as error:
        report.update(status='failed', error=type(error).__name__+': '+str(error))
    finally:
        if job.handle:
            job.terminate()
            if process:
                process.wait(timeout=10)
            report['cleanup'] = job.account()
            job.close()
        report['wall_seconds'] = time.monotonic()-started
        save(out/'result.local.json', report)
    print(json.dumps({k: v for k, v in report.items() if k not in ('properties','command')}, indent=2))
    return 0 if report['status'] == 'completed' else 2


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=['prepare','execute'])
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.stage == 'prepare':
        print(json.dumps(prepare(args.output), indent=2))
    else:
        raise SystemExit(execute(args.output))
