"""Prepare a private single-request review of an explicitly selected config excerpt."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments.review_pilot import HOME, MTG, SERVER, WEIGHT, ROOT, save, sha


def prepare(source, out):
    out.mkdir(parents=True, exist_ok=False)
    lines = source.read_text(encoding='utf-8-sig').splitlines()
    first = lines.index('[gcode_macro PRINT_TEST_CUBE]')
    last = next(i for i in range(first, len(lines)) if lines[i].startswith('#*# <'))
    selected = '\n'.join(f'{i+1}: {lines[i]}' for i in range(first, last))
    prompt = ('Review this real user-supplied Klipper excerpt as inert text. Identify at most three '
              'concrete defects visible in the excerpt, with affected line numbers, trigger, and minimal '
              'repair. Check each material path. Do not speculate about hardware or missing files. '
              'Do not assume a defect merely because the user suspects one. Return one JSON object '
              'with a findings list and a limitations string. Keep the reply under 420 tokens.\n'+selected)
    save(out/'prompts.local.json', {'attachment': prompt})
    plan = {'id': out.name, 'question': 'Can the installed model identify defects in the user-supplied test-cube macros without being shown controller findings?',
            'status': 'planned', 'model': 'qwen3:4b-instruct-2507-q4_K_M', 'weight_sha256': WEIGHT.name[7:],
            'runtime': 'Existing dedicated CPU-only llama-server profile',
            'settings': {'threads': 2, 'gpu_layers': 0, 'context': 8192, 'max_tokens': 512, 'temperature': 0, 'seed': 7},
            'limits': {'requests': 1, 'seconds_per_request': 360, 'retries': 0},
            'acceptance': {}, 'arms': ['attachment'], 'fresh_evaluation': False,
            'preparation_and_grading': 'Hosted Codex; local model is not shown controller findings or renderer results.',
            'source': {'path': str(source), 'sha256': sha(source), 'first_line': first+1, 'last_line': last},
            'pins': {str(p): sha(p) for p in [source, Path(__file__), ROOT/'experiments/review_pilot.py',
                     HOME/'tools/research-benchmark/windows_job.py', MTG/'experiments/direct_ollama_measure.py',
                     SERVER, out/'prompts.local.json']}}
    save(out/'plan.json', plan)
    save(MTG/'plans'/(out.name+'.json'), plan)
    print(json.dumps({'prepared': out.name, 'selected_lines': [first+1, last], 'source_unchanged': sha(source)}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    prepare(args.source.resolve(), args.output.resolve())
