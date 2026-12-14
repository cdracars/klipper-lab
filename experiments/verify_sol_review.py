"""Verify the hosted reviewer's two described repairs without executing G-code."""
import argparse
import ast
import configparser
import json
from pathlib import Path
import re


class RejectedMaterial(ValueError):
    pass


def verify(source):
    from jinja2.sandbox import SandboxedEnvironment
    cfg = configparser.RawConfigParser(strict=False, inline_comment_prefixes=(';', '#'))
    cfg.read_string(source.read_text(encoding='utf-8-sig'))
    variables = {key.removeprefix('variable_'): ast.literal_eval(value)
                 for key, value in cfg.items('gcode_macro PRINT_TEST_CUBE')
                 if key.startswith('variable_')}
    before = cfg.get('gcode_macro _PRINT_CUBE_START', 'gcode')
    target = '{% set BED = printer["gcode_macro PRINT_TEST_CUBE"].abs_bed_temp%}'
    assert before.count(target) == 1
    after = before.replace(target, target+'\n{% set CHAMBER = printer["gcode_macro PRINT_TEST_CUBE"].abs_chamber_temp %}')
    # Translate the reviewer's rejection instruction into Klipper expression syntax.
    after, count = re.subn(r'{% else %}\s*{% endif %}',
                          '{% else %}\n{ action_raise_error("MATERIAL must be ABS or PLA") }\n{% endif %}', after)
    assert count == 1
    env = SandboxedEnvironment('{%', '%}', '{', '}')
    env.globals.clear()

    def reject(message):
        raise RejectedMaterial(message)

    env.globals['action_raise_error'] = reject

    def render(template, params):
        try:
            text = env.from_string(template).render(params=params, printer={'gcode_macro PRINT_TEST_CUBE': variables})
            return {'status': 'rendered', 'print_start': next(line.strip() for line in text.splitlines()
                    if line.strip().startswith('PRINT_START ')), 'print_command_emitted': 'SDCARD_PRINT_FILE' in text}
        except RejectedMaterial as error:
            return {'status': 'rejected', 'reason': str(error), 'print_command_emitted': False}

    cases = [('ABS', {'MATERIAL': 'ABS'}), ('PLA', {'MATERIAL': 'PLA'}),
             ('unsupported', {'MATERIAL': 'XXX'}), ('missing', {})]
    results = {name: {'before': render(before, params), 'after': render(after, params)} for name, params in cases}
    expected = str(variables['abs_chamber_temp'])
    checks = {
        'ABS_target_corrected': results['ABS']['after']['print_start'].endswith('CHAMBER='+expected),
        'ABS_was_missing_target': results['ABS']['before']['print_start'].endswith('CHAMBER='),
        'PLA_unchanged': results['PLA']['before'] == results['PLA']['after'],
        'unsupported_rejected_before_print': results['unsupported']['after']['status'] == 'rejected',
        'missing_rejected_before_print': results['missing']['after']['status'] == 'rejected',
    }
    return {'checks': checks, 'cases': results,
            'limits': 'Controller translated descriptive repairs. Sandboxed template rendering only; no includes, firmware startup, G-code execution or hardware validation.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    result = verify(args.source)
    args.output.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(json.dumps(result['checks']))
    raise SystemExit(0 if all(result['checks'].values()) else 1)
