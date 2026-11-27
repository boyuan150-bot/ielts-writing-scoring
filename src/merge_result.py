"""Merge validated scoring and correction JSON in the Dify code node."""
import json
import math
import re

def _object(text: str, label: str) -> dict:
    if not isinstance(text, str):
        raise ValueError(label + ' must be a JSON string')
    text = text.strip()
    if text.startswith('```'):
        match = re.fullmatch(r'```(?:json)?\s*([\s\S]*?)\s*```', text, re.IGNORECASE)
        if not match:
            raise ValueError(label + ' has an invalid code fence')
        text = match.group(1)
    try:
        value = json.loads(text)
    except (json.JSONDecodeError, TypeError) as exc:
        raise ValueError(label + ' is not valid JSON') from exc
    if not isinstance(value, dict):
        raise ValueError(label + ' must be an object')
    return value

def main(judge_output: str, error_output: str) -> dict:
    judge = _object(judge_output, 'judge_output')
    final = judge if 'overall' in judge else judge.get('最终结果')
    if not isinstance(final, dict):
        raise ValueError('judge_output is missing the scoring object')
    for name in ('overall', 'task', 'coherence', 'lexical', 'grammar'):
        value = final.get(name)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError('Missing or non-numeric score: ' + name)
        if not math.isfinite(value) or not 0 <= value <= 9:
            raise ValueError('Score outside 0–9: ' + name)
    errors = _object(error_output, 'error_output')
    error_list = errors.get('errors')
    if not isinstance(error_list, list):
        raise ValueError('error_output.errors must be a list')
    for item in error_list:
        if not isinstance(item, dict) or not all(
            isinstance(item.get(k), str)
            for k in ('type', 'original', 'correction', 'explanation')
        ):
            raise ValueError('Invalid correction item')
    for key in ('overall_comment', 'task_comment', 'coherence_comment',
                'lexical_comment', 'grammar_comment'):
        if key in final and not isinstance(final[key], str):
            raise ValueError('Comment must be a string: ' + key)
    result = {
        'overall_band': final['overall'],
        'band_scores': {
            'task_achievement': final['task'],
            'coherence_cohesion': final['coherence'],
            'lexical_resource': final['lexical'],
            'grammatical_range': final['grammar'],
        },
        'feedback': final.get('overall_comment', ''),
        'comments': {k: final.get(k + '_comment', '')
                     for k in ('task', 'coherence', 'lexical', 'grammar')},
        'errors': error_list,
    }
    return {'result': json.dumps(result, ensure_ascii=False, allow_nan=False)}
