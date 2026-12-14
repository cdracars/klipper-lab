"""One local revision using observed checker feedback, with no hosted answer input."""
import argparse
import ast
import configparser
import json
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments.review_pilot import HOME, MTG, SERVER, WEIGHT, ROOT, save, sha


class RejectedMaterial(ValueError):
    pass


def source_parts(source):
    cfg = configparser.RawConfigParser(strict=False, inline_comment_prefixes=(';', '#'))
    cfg.read_string(source.read_text(encoding='utf-8-sig'))
    variables = {key.removeprefix('variable_'): ast.literal_eval(value)
                 for key, value in cfg.items('gcode_macro PRINT_TEST_CUBE') if key.startswith('variable_')}
    return cfg.get('gcode_macro _PRINT_CUBE_START', 'gcode'), variables


def render_cases(body, variables):
    from jinja2 import nodes
    from jinja2.sandbox import SandboxedEnvironment
    if not isinstance(body, str) or not body or len(body) > 16000:
        raise ValueError('Missing or oversized repaired_gcode')
    env = SandboxedEnvironment('{%', '%}', '{', '}')
    env.globals.clear()
    tree = env.parse(body)
    forbidden = (nodes.For, nodes.Macro, nodes.Include, nodes.Import, nodes.FromImport,
                 nodes.Extends, nodes.Block, nodes.Pow, nodes.Mul)
    if list(tree.find_all(forbidden)):
        raise ValueError('Template outside bounded branch-review profile')
    for call in tree.find_all(nodes.Call):
        if not isinstance(call.node, nodes.Name) or call.node.name != 'action_raise_error':
            raise ValueError('Only the controlled rejection action is supported')

    def reject(message):
        raise RejectedMaterial(message)

    env.globals['action_raise_error'] = reject
    template = env.from_string(body)
    results = {}
    for name, params in [('ABS', {'MATERIAL': 'ABS'}), ('PLA', {'MATERIAL': 'PLA'}),
                         ('unsupported', {'MATERIAL': 'XXX'}), ('missing', {})]:
        try:
            text = template.render(params=params, printer={'gcode_macro PRINT_TEST_CUBE': variables})
            lines = [line.strip() for line in text.splitlines() if line.strip() and not line.lstrip().startswith('#')]
            results[name] = {'status': 'rendered', 'lines': lines}
        except RejectedMaterial as error:
            results[name] = {'status': 'rejected', 'reason': str(error), 'lines': []}
    return results


def check_candidate(body, original, variables):
    expected_print = [line.strip() for line in original.splitlines() if line.strip().startswith('SDCARD_PRINT_FILE ')]
    assert len(expected_print) == 1
    variants = [variables, {**variables, 'abs_he_temp': 240, 'abs_bed_temp': 90,
                           'abs_chamber_temp': 38, 'pla_he_temp': 205, 'pla_bed_temp': 55}]
    checks, observations = {}, []
    for index, values in enumerate(variants):
        cases = render_cases(body, values)
        observations.append(cases)
        for material, prefix, chamber in [('ABS', 'abs', values['abs_chamber_temp']), ('PLA', 'pla', 0)]:
            row = cases[material]
            starts = [line for line in row['lines'] if line.startswith('PRINT_START ')]
            args = dict(re.findall(r'(EXTRUDER|BED|CHAMBER)=([^\s]+)', starts[0])) if len(starts) == 1 else {}
            try:
                actual = {key: float(value) for key, value in args.items()}
            except ValueError:
                actual = {}
            expected = {'EXTRUDER': values[prefix+'_he_temp'], 'BED': values[prefix+'_bed_temp'], 'CHAMBER': chamber}
            checks[f'{index}_{material}_targets'] = row['status'] == 'rendered' and actual == expected
            prints = [line for line in row['lines'] if line.startswith('SDCARD_PRINT_FILE ')]
            checks[f'{index}_{material}_print_preserved'] = prints == expected_print
        for material in ('unsupported', 'missing'):
            checks[f'{index}_{material}_rejected'] = cases[material]['status'] == 'rejected'
    return {'passed': all(checks.values()), 'checks': checks, 'observations': observations,
            'limits': 'Bounded sandboxed template profile; no includes, firmware, G-code execution or hardware validation.'}


def prepare(source, prior, out):
    out.mkdir(parents=True, exist_ok=False)
    baseline_path = out/'baseline.local.json'
    command = ['wsl.exe', '-d', 'Ubuntu-26.04', '--exec', 'python3', '-B',
               '/mnt/c/Users/cdrac/code/klipper-lab/experiments/feedback_revision.py',
               'baseline', str(source).replace('C:', '/mnt/c').replace('\\', '/'),
               str(baseline_path).replace('C:', '/mnt/c').replace('\\', '/')]
    subprocess.run(command, check=True, capture_output=True, timeout=20)
    baseline = json.loads(baseline_path.read_text(encoding='utf-8'))
    old = json.loads((prior/'attachment-raw.local.json').read_text(encoding='utf-8'))['choices'][0]['message']['content']
    excerpt = json.loads((prior/'prompts.local.json').read_text(encoding='utf-8'))['attachment'].split('\n', 1)[1]
    prompt = ('Revise your previous Klipper review using the local observations below. The observations '
              'are from a parser and sandboxed Jinja renderer, not another model. Retract claims contradicted '
              'by the observations. Return JSON with findings, retracted_claims, repaired_gcode, limitations. '
              'Keep findings and retractions brief. repaired_gcode must contain the entire replacement '
              'gcode body of _PRINT_CUBE_START as one JSON string, without the config section header. '
              'Preserve the intended temperatures and print command. Handle supported, unsupported and '
              'missing material. Do not propose changes outside this excerpt. Keep the reply under 420 tokens.\n'
              +json.dumps({'excerpt': excerpt, 'your_previous_response': old, 'local_observations': baseline}))
    save(out/'prompts.local.json', {'revision': prompt})
    pins = [source, Path(__file__), ROOT/'experiments/review_pilot.py',
            HOME/'tools/research-benchmark/windows_job.py', MTG/'experiments/direct_ollama_measure.py',
            SERVER, prior/'attachment-raw.local.json', prior/'prompts.local.json', baseline_path, out/'prompts.local.json']
    plan = {'id': out.name, 'status': 'planned', 'question': 'Can local checker feedback correct the prior Qwen review and produce an executable repair in one revision?',
            'prior_experiment_ids': ['klipper-review-20261214-user-config'],
            'repeat_reason': 'Changed hypothesis: feedback-assisted revision of its own real failed review, not another blind repetition.',
            'model': 'qwen3:4b-instruct-2507-q4_K_M', 'weight_sha256': WEIGHT.name[7:],
            'runtime': 'Existing dedicated CPU-only llama-server profile', 'settings': {'threads': 2, 'gpu_layers': 0, 'context': 8192, 'max_tokens': 512, 'temperature': 0, 'seed': 7},
            'limits': {'requests': 1, 'seconds_per_request': 360, 'retries': 0}, 'arms': ['revision'], 'acceptance': {},
            'repair_acceptance': 'Both material targets and original print command preserved for actual and perturbed declared values; missing and unsupported material reject. Claims and retractions reviewed separately.',
            'fresh_evaluation': False, 'preparation_and_grading': 'Hosted Codex controller; model inference and checker execution local. No Sol response or repair is supplied.',
            'pins': {str(path): sha(path) for path in pins}}
    save(out/'plan.json', plan)
    save(MTG/'plans'/(out.name+'.json'), plan)
    print(json.dumps({'registered': out.name, 'requests': 1, 'prompt_sha256': sha(out/'prompts.local.json')}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=['prepare', 'baseline', 'check'])
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--prior', type=Path)
    args = parser.parse_args()
    if args.stage == 'prepare':
        prepare(args.source.resolve(), args.prior.resolve(), args.output.resolve())
    else:
        original, variables = source_parts(args.source)
        if args.stage == 'baseline':
            result = {'parser_sections_found': ['gcode_macro PRINT_TEST_CUBE', 'gcode_macro _PRINT_CUBE_START'],
                      'declared_variables': variables, 'cases': render_cases(original, variables)}
        else:
            try:
                response = json.loads((args.output/'revision-raw.local.json').read_text(encoding='utf-8'))
                answer = json.loads(response['choices'][0]['message']['content'])
                result = check_candidate(answer.get('repaired_gcode'), original, variables)
            except Exception as error:
                result = {'passed': False, 'error': type(error).__name__+': '+str(error)}
        destination = args.output if args.stage == 'baseline' else args.output/'repair-checks.local.json'
        save(destination, result)
        print(json.dumps(result if args.stage == 'check' else {'baseline_recorded': True}))
        if args.stage == 'check':
            raise SystemExit(0 if result['passed'] else 2)
