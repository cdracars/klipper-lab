"""Offline parser and Jinja checks. Does not execute emitted G-code or follow includes."""
import argparse
import ast
import configparser
import json
from pathlib import Path
import sys


def inspect(source):
    import jinja2
    from jinja2.sandbox import SandboxedEnvironment
    text = source.read_text(encoding='utf-8-sig')
    cfg = configparser.RawConfigParser(strict=False, inline_comment_prefixes=(';', '#'))
    cfg.read_string(text)
    # Same delimiter configuration as the indexed Klipper gcode_macro source.
    env = SandboxedEnvironment('{%', '%}', '{', '}')
    env.globals.clear()
    template = env.from_string(cfg.get('gcode_macro _PRINT_CUBE_START', 'gcode'))
    variables = {key.removeprefix('variable_'): ast.literal_eval(value)
                 for key, value in cfg.items('gcode_macro PRINT_TEST_CUBE')
                 if key.startswith('variable_')}
    printer = {'gcode_macro PRINT_TEST_CUBE': variables}
    renders = {}
    for material in ('ABS', 'PLA', 'XXX'):
        rendered = template.render(params={'MATERIAL': material}, printer=printer)
        renders[material] = next(line.strip() for line in rendered.splitlines()
                                 if line.strip().startswith('PRINT_START '))
    checks = {'SET_CHAMBER_is_own_section': cfg.has_section('gcode_macro SET_CHAMBER'),
              'scanner_is_own_section_in_this_file': cfg.has_section('scanner'),
              'controller_fan_has_no_thermal_option': not cfg.has_option('controller_fan controller_fan', 'pullup_resistor'),
              'ABS_uses_declared_chamber_target': f'CHAMBER={variables["abs_chamber_temp"]}' in renders['ABS'],
              'PLA_passes_explicit_zero_chamber': 'CHAMBER=0' in renders['PLA']}
    return {'checks': checks, 'renders': renders, 'jinja_version': jinja2.__version__,
            'limits': 'Sandboxed rendering of the reviewed macro with Klipper delimiters and default undefined behavior. No includes, G-code execution, Klipper startup or hardware checks; installed Jinja version may differ from printer.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    result = inspect(args.source)
    args.output.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(json.dumps(result, indent=2))
    sys.exit(0 if all(result['checks'].values()) else 1)
