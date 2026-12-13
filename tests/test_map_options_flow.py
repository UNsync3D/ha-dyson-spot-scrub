"""Options form regression tests: real voluptuous, small HA UI adapters.

The frontend selectors/section serializer still need a Home Assistant smoke test.
"""
import importlib
import json
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch

import voluptuous as vol


def module(name, **attributes):
    result = ModuleType(name)
    result.__dict__.update(attributes)
    return result


class Flow:
    def __init_subclass__(cls, **kwargs):
        pass

    def async_show_form(self, **kwargs):
        return {'type': 'form', **kwargs}

    def async_create_entry(self, **kwargs):
        return {'type': 'create_entry', **kwargs}


class Selector:
    def __init__(self, config=None):
        self.config = config

    def __call__(self, value):
        return value


class Section:
    def __init__(self, schema, options):
        self.schema, self.options = schema, options

    def __call__(self, value):
        return self.schema(value)


class MapOptionsFlowTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        package = module('map_flow_integration')
        package.__path__ = [str(Path(__file__).resolve().parents[1] /
                                'custom_components/dyson_spot_scrub')]
        entries = module('homeassistant.config_entries', ConfigFlow=Flow, OptionsFlow=Flow)
        selectors = SimpleNamespace(BooleanSelector=Selector, ColorRGBSelector=Selector,
                                    NumberSelector=Selector, NumberSelectorConfig=dict,
                                    NumberSelectorMode=SimpleNamespace(SLIDER='slider'),
                                    SelectSelector=Selector, SelectSelectorConfig=dict,
                                    SelectSelectorMode=SimpleNamespace(DROPDOWN='dropdown'))
        modules = {
            'map_flow_integration': package,
            'homeassistant': module('homeassistant', config_entries=entries),
            'homeassistant.config_entries': entries,
            'homeassistant.core': module('homeassistant.core', callback=lambda fn: fn),
            'homeassistant.data_entry_flow': module('homeassistant.data_entry_flow',
                                                    FlowResult=dict, section=Section),
            'homeassistant.helpers': module('homeassistant.helpers', selector=selectors),
            'map_flow_integration.dyson_api': module('map_flow_integration.dyson_api',
                authenticate_v1=None, initiate_v3_auth=None, verify_v3_auth=None,
                MYDYSON_APP_VERSION="0", get_minimum_app_version=None,
                get_user_status=None, version_tuple=None,
                get_devices=None, DysonAuthError=Exception, DysonApiError=Exception),
        }
        self.enterContext(patch.dict(sys.modules, modules))
        self.flow_module = importlib.import_module('map_flow_integration.config_flow')
        self.flow = self.flow_module.DysonOptionsFlow()
        self.flow.config_entry = SimpleNamespace(options={'log_mqtt': True})

    async def test_collapsed_defaults_and_unchecked_switches(self):
        result = await self.flow.async_step_init()
        schema = result['data_schema']
        values = schema({})
        self.assertEqual(values['map_retention_minutes'], 5)
        self.assertFalse(values['map_keep_last'])
        self.assertEqual(values['line_settings_section']['map_glow_width'], 10)
        # Floor shading can be turned off even while the styling sections are hidden.
        self.assertTrue(values['visibility_settings_section']['map_floor_fill'])
        self.assertTrue(values['visibility_settings_section']['map_show_dock'])
        for marker, section in schema.schema.items():
            if isinstance(section, Section):
                self.assertTrue(section.options['collapsed'])
        # False booleans must not act like required checkboxes in the frontend.
        for marker in schema.schema:
            if str(marker) in ('map_keep_last', 'map_transparent_background'):
                self.assertIsInstance(marker, vol.Optional)
        values['visibility_settings_section'] = {
            key: False if isinstance(value, bool) else value
            for key, value in values['visibility_settings_section'].items()}
        values['line_settings_section']['map_glow_width'] = 0
        saved = await self.flow.async_step_init(values)
        self.assertEqual(saved['type'], 'create_entry')
        self.assertFalse(saved['data']['map_show_dock'])
        self.assertEqual(saved['data']['map_glow_width'], 0)
        self.assertTrue(saved['data']['log_mqtt'])
        self.assertNotIn('line_settings_section', saved['data'])

    async def test_partial_submission_preserves_existing_and_reopens(self):
        self.flow.config_entry.options.update(map_path_width=12, map_show_grid=True)
        result = await self.flow.async_step_init({'map_retention_minutes': 0})
        self.assertEqual(result['data']['map_path_width'], 12)
        self.assertTrue(result['data']['map_show_grid'])
        self.flow.config_entry.options = result['data']
        form = await self.flow.async_step_init()
        values = form['data_schema']({})
        self.assertEqual(values['map_retention_minutes'], 0)
        self.assertEqual(values['line_settings_section']['map_path_width'], 12)

    async def test_invalid_values_are_not_silently_saved(self):
        for value in [-1, 26, True, '6']:
            result = await self.flow.async_step_init({'line_settings_section': {'map_glow_width': value}})
            self.assertEqual(result['type'], 'form')
            self.assertEqual(result['errors']['base'], 'invalid_map_option')
        result = await self.flow.async_step_init({'visibility_settings_section': 'invalid'})
        self.assertEqual(result['errors']['base'], 'invalid_map_option')


    async def test_styling_sections_are_hidden_for_the_release(self):
        """Legacy styling stays hidden; rule colors have their own section."""
        result = await self.flow.async_step_init()
        names = [str(marker) for marker in result['data_schema'].schema]
        self.assertEqual([n for n in names if n.endswith('_section')],
                         ['line_settings_section', 'visibility_settings_section', 'rule_colors_section'])
        saved = await self.flow.async_step_init({'outside_walls_section': {
            'map_wall_color': [255, 0, 0]}})
        self.assertNotIn('map_wall_color', saved.get('data', {}))

    async def test_one_section_per_map_element(self):
        """With styling switched on: outside walls, walls between rooms, doors,
        floor and keep-out zones each get their own section, stored flat."""
        options = sys.modules['map_flow_integration.map_options']
        self.enterContext(patch.object(self.flow_module, 'MAP_STYLING_ENABLED', True))
        self.enterContext(patch.object(options, 'MAP_STYLING_ENABLED', True))
        result = await self.flow.async_step_init()
        schema = result['data_schema']
        values = schema({})
        expected = {
            'outside_walls_section': {'map_wall_style': 'solid', 'map_wall_thickness_cm': 5},
            'inner_walls_section': {'map_inner_wall_style': 'solid',
                                    'map_inner_wall_thickness_cm': 5},
            'doors_section': {'map_door_style': 'dashed', 'map_door_thickness_cm': 3},
            'floor_section': {'map_floor_color': [18, 18, 20]},
            'keepout_section': {'map_keepout_style': 'dashed',
                                'map_keepout_color': [245, 158, 11]},
        }
        for section, fields in expected.items():
            for key, value in fields.items():
                self.assertEqual(values[section][key], value, (section, key))
        self.assertNotIn('map_floor_fill', values['line_settings_section'])
        # Floor shading on/off is a visible element (usable while styling is hidden).
        self.assertNotIn('map_floor_fill', values['floor_section'])
        self.assertTrue(values['visibility_settings_section']['map_floor_fill'])
        names = [str(marker) for marker in schema.schema]
        self.assertEqual(names[names.index('line_settings_section') + 1:
                               names.index('visibility_settings_section')], list(expected))
        for marker, section in schema.schema.items():
            if isinstance(section, Section):
                self.assertTrue(section.options['collapsed'], str(marker))
        fields = {str(k): v for marker, section in schema.schema.items()
                  if isinstance(section, Section) for k, v in section.schema.schema.items()}
        self.assertEqual(fields['map_wall_style'].config['options'], ['solid', 'dashed'])
        self.assertEqual(fields['map_wall_thickness_cm'].config['unit_of_measurement'], 'cm')
        saved = await self.flow.async_step_init({
            'outside_walls_section': {'map_wall_style': 'dashed', 'map_wall_thickness_cm': 8,
                                      'map_wall_color': [255, 0, 0]},
            'floor_section': {'map_room_fill_color': [10, 20, 30]},
            'visibility_settings_section': {'map_floor_fill': False}})
        self.assertEqual(saved['type'], 'create_entry')
        self.assertEqual(saved['data']['map_wall_style'], 'dashed')
        self.assertEqual(saved['data']['map_wall_thickness_cm'], 8)
        self.assertFalse(saved['data']['map_floor_fill'])
        self.assertEqual(saved['data']['map_room_fill_color'], [10, 20, 30])
        self.assertFalse(any(key.endswith('_section') for key in saved['data']))
        for section, bad in (('outside_walls_section', {'map_wall_style': 'dotted'}),
                             ('doors_section', {'map_door_thickness_cm': 0}),
                             ('outside_walls_section', {'map_wall_thickness_cm': 31}),
                             ('floor_section', {'map_floor_color': [300, 0, 0]})):
            result = await self.flow.async_step_init({section: bad})
            self.assertEqual(result['errors']['base'], 'invalid_map_option', bad)

    async def test_rule_visibility_switches_save_and_reopen_independently(self):
        self.flow.config_entry.options.update(map_show_restrictions=True, map_show_vacuum_only=True)
        result = await self.flow.async_step_init()
        visible = result['data_schema']({})['visibility_settings_section']
        self.assertTrue(visible['map_show_restrictions'])
        self.assertFalse(visible['map_show_thresholds'])
        self.assertFalse(visible['map_show_mop_only'])
        self.assertTrue(visible['map_show_vacuum_only'])
        saved = await self.flow.async_step_init({'visibility_settings_section': {
            'map_show_thresholds': True, 'map_show_mop_only': True,
            'map_show_restrictions': False}})
        self.assertEqual(saved['type'], 'create_entry')
        self.assertFalse(saved['data']['map_show_restrictions'])
        self.assertTrue(saved['data']['map_show_thresholds'])
        self.assertTrue(saved['data']['map_show_mop_only'])
        self.assertTrue(saved['data']['map_show_vacuum_only'])
        self.assertTrue(saved['data']['log_mqtt'])
        self.flow.config_entry.options = saved['data']
        reopened = await self.flow.async_step_init()
        visible = reopened['data_schema']({})['visibility_settings_section']
        self.assertFalse(visible['map_show_restrictions'])
        self.assertTrue(visible['map_show_mop_only'])

    async def test_rule_visibility_rejects_non_boolean_submission(self):
        result = await self.flow.async_step_init({'visibility_settings_section': {'map_show_mop_only': 'true'}})
        self.assertEqual(result['errors']['base'], 'invalid_map_option')

    async def test_rule_icons_default_order_save_and_reopen(self):
        rule_keys = ['map_show_restrictions', 'map_show_thresholds', 'map_show_mop_only', 'map_show_vacuum_only']
        self.flow.config_entry.options.update({key: True for key in rule_keys})
        form = await self.flow.async_step_init()
        visible = form['data_schema']({})['visibility_settings_section']
        self.assertTrue(visible['map_show_rule_icons'])
        names = list(visible)
        index = names.index('map_show_rule_icons')
        self.assertEqual(names[index - 4:index], rule_keys)
        self.assertFalse(any(key.startswith('map_rule_') for key in names))
        saved = await self.flow.async_step_init({'visibility_settings_section': {'map_show_rule_icons': False}})
        self.assertEqual(saved['type'], 'create_entry')
        self.assertFalse(saved['data']['map_show_rule_icons'])
        self.assertTrue(all(saved['data'][key] for key in rule_keys))
        self.flow.config_entry.options = saved['data']
        reopened = await self.flow.async_step_init()
        self.assertFalse(reopened['data_schema']({})['visibility_settings_section']['map_show_rule_icons'])

    async def test_rule_colors_save_restore_standard_and_reopen_independently(self):
        colors = ([230, 40, 60], [40, 180, 90], [40, 100, 230], [190, 80, 220])
        submitted = {}
        for (standard, color), value in zip(self.flow_module.MAP_RULE_COLOR_OPTIONS.values(), colors):
            submitted.update({standard: False, color: value})
        saved = await self.flow.async_step_init({'rule_colors_section': submitted})
        self.assertEqual(saved['type'], 'create_entry')
        self.assertTrue(saved['data']['log_mqtt'])
        self.flow.config_entry.options = saved['data']
        reopened = await self.flow.async_step_init()
        visible = reopened['data_schema']({})['rule_colors_section']
        for key, value in submitted.items():
            self.assertEqual(visible[key], value)
        standard, color = self.flow_module.MAP_RULE_COLOR_OPTIONS['keepOut']
        reset = await self.flow.async_step_init({'rule_colors_section': {standard: True}})
        self.assertTrue(reset['data'][standard])
        self.assertEqual(reset['data'][color], colors[0], 'custom choice is remembered')
        for key, value in submitted.items():
            if key != standard:
                self.assertEqual(reset['data'][key], value)

    async def test_rule_color_submission_rejects_bad_rgb_and_non_boolean_modes(self):
        for standard, color in self.flow_module.MAP_RULE_COLOR_OPTIONS.values():
            for values in ({standard: 'false'}, {color: [True, 2, 3]}, {color: [256, 2, 3]},
                           {color: [1, 2]}, {color: '#ffffff'}):
                result = await self.flow.async_step_init({'rule_colors_section': values})
                self.assertEqual(result['type'], 'form')
                self.assertEqual(result['errors']['base'], 'invalid_map_option')
                sections = {str(marker): section for marker, section in result['data_schema'].schema.items()
                            if isinstance(section, Section)}
                self.assertFalse(sections['rule_colors_section'].options['collapsed'])
                self.assertTrue(sections['visibility_settings_section'].options['collapsed'])

    async def test_color_section_reuses_saved_flat_values_and_stays_collapsed(self):
        stored = {'map_show_restrictions': True, 'map_show_rule_icons': False}
        for standard, color in self.flow_module.MAP_RULE_COLOR_OPTIONS.values():
            stored.update({standard: False, color: [15, 120, 230]})
        self.flow.config_entry.options.update(stored)
        form = await self.flow.async_step_init()
        values = form['data_schema']({})
        sections = {str(marker): section for marker, section in form['data_schema'].schema.items()
                    if isinstance(section, Section)}
        self.assertTrue(sections['rule_colors_section'].options['collapsed'])
        self.assertEqual(set(values['rule_colors_section']), set(self.flow_module.MAP_RULE_COLOR_DEFAULTS))
        for key, value in stored.items():
            group = 'rule_colors_section' if key.startswith('map_rule_') else 'visibility_settings_section'
            self.assertEqual(values[group][key], value)
        saved = await self.flow.async_step_init({'visibility_settings_section': {'map_show_grid': True}})
        for key, value in stored.items():
            self.assertEqual(saved['data'][key], value)
        self.assertNotIn('rule_colors_section', saved['data'])
        self.assertNotIn('visibility_settings_section', saved['data'])

    def test_every_option_has_a_label(self):
        strings = json.loads((Path(__file__).resolve().parents[1] /
                              'custom_components/dyson_spot_scrub/strings.json').read_text())
        sections = strings['options']['step']['init']['sections']
        for name, defaults in self.flow_module.MAP_WALL_SECTIONS.items():
            self.assertEqual(set(sections[name]['data']), set(defaults), name)

if __name__ == '__main__':
    unittest.main()
