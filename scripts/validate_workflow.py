from pathlib import Path
from collections import Counter, deque
import json
import re
import yaml

ROOT = Path(__file__).resolve().parents[1]
doc = yaml.safe_load((ROOT / 'workflows/ielts-scoring.yml').read_text(encoding='utf-8'))
graph = doc['workflow']['graph']
nodes = {n['id']: n['data'] for n in graph['nodes']}
assert len(nodes) == len(graph['nodes']) == 11
assert len(graph['edges']) == 13
assert doc['workflow']['environment_variables'] == []
indegree = {k: 0 for k in nodes}
outgoing = {k: [] for k in nodes}
for edge in graph['edges']:
    assert edge['source'] in nodes and edge['target'] in nodes
    indegree[edge['target']] += 1
    outgoing[edge['source']].append(edge['target'])
queue = deque(k for k, v in indegree.items() if not v)
seen = []
while queue:
    node_id = queue.popleft()
    seen.append(node_id)
    for nxt in outgoing[node_id]:
        indegree[nxt] -= 1
        if not indegree[nxt]: queue.append(nxt)
assert len(seen) == len(nodes), 'Workflow contains a cycle'
assert seen[0] == 'start'
for node_id, data in nodes.items():
    for variable in data.get('variables', []):
        selector = variable.get('value_selector')
        if selector: assert selector[0] in nodes
    for output in data.get('outputs', []) if isinstance(data.get('outputs'), list) else []:
        assert output['value_selector'][0] in nodes
    for prompt in data.get('prompt_template', []):
        for ref in re.findall(r'\{\{#([^#]+)#\}\}', prompt['text']):
            assert ref == 'context' or ref.split('.')[0] in nodes
    if data['type'] == 'code':
        assert data['code'] == (ROOT / 'src/merge_result.py').read_text(encoding='utf-8')
    if data['type'] == 'knowledge-retrieval':
        assert data['dataset_ids'] == [], 'Public template must not carry a private KB binding'
types = Counter(n['type'] for n in nodes.values())
assert types['llm'] == 6
print(json.dumps({'status': 'PASS', 'nodes': len(nodes), 'edges': len(graph['edges']),
                  'llm_nodes': types['llm'], 'knowledge_base': 'configure before live run',
                  'validation_scope': 'offline only'}, ensure_ascii=False))
