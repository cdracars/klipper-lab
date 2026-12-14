"""Calibrate the actual renderer checker against valid repairs and wrong targets."""
import importlib.util
import unittest
from experiments.feedback_revision import check_candidate, render_cases

HAS_JINJA = importlib.util.find_spec('jinja2') is not None
VALUES = {'abs_he_temp': 230, 'abs_bed_temp': 95, 'abs_chamber_temp': 36, 'pla_he_temp': 200, 'pla_bed_temp': 50}
ORIGINAL = 'PRINT_START EXTRUDER=230 BED=95 CHAMBER=\nSDCARD_PRINT_FILE FILENAME="fixture.gcode"'
REPAIR = '''{% if params.MATERIAL|default('') == 'ABS' %}
{% set t = printer['gcode_macro PRINT_TEST_CUBE'] %}
PRINT_START EXTRUDER={t.abs_he_temp} BED={t.abs_bed_temp} CHAMBER={t.abs_chamber_temp}
{% elif params.MATERIAL|default('') == 'PLA' %}
{% set t = printer['gcode_macro PRINT_TEST_CUBE'] %}
PRINT_START EXTRUDER={t.pla_he_temp} BED={t.pla_bed_temp} CHAMBER=0
{% else %}
{action_raise_error('unsupported')}
{% endif %}
SDCARD_PRINT_FILE FILENAME="fixture.gcode"'''


@unittest.skipUnless(HAS_JINJA, 'Run these renderer tests with the existing WSL Jinja package')
class FeedbackChecks(unittest.TestCase):
    def test_correct_repair_passes_actual_and_changed_targets(self):
        self.assertTrue(check_candidate(REPAIR, ORIGINAL, VALUES)['passed'])

    def test_zero_target_and_omitted_rejection_are_detected(self):
        for broken in (REPAIR.replace('{t.abs_chamber_temp}', '0'),
                       REPAIR.replace("{action_raise_error('unsupported')}", '')):
            self.assertFalse(check_candidate(broken, ORIGINAL, VALUES)['passed'])

    def test_hardcoded_targets_fail_perturbation(self):
        frozen = REPAIR
        for key, value in VALUES.items():
            frozen = frozen.replace('{t.'+key+'}', str(value))
        self.assertFalse(check_candidate(frozen, ORIGINAL, VALUES)['passed'])

    def test_print_command_changes_are_detected(self):
        self.assertFalse(check_candidate(REPAIR.replace('fixture.gcode', 'other.gcode'), ORIGINAL, VALUES)['passed'])

    def test_unbounded_or_unsupported_calls_are_refused(self):
        for body in ("{% for n in range(5) %}x{% endfor %}", '{unknown()}', "{'x' * 999999}"):
            with self.subTest(body=body), self.assertRaises(ValueError):
                render_cases(body, VALUES)


if __name__ == '__main__':
    unittest.main()
