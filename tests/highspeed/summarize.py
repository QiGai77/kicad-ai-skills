"""Extract review evidence without copying projects or their libraries."""
import json
import sys
from collections import Counter
from pathlib import Path


def summarize(path):
    report = json.loads(path.read_text())
    if report['failures'] or not report['source_unchanged']:
        raise ValueError('incomplete or changed source')
    checks = report['checks']
    projections = checks['return']
    functions = checks['functions']
    output = dict(kicad=report['kicad'], config_sha256=report['config_sha256'],
                  input_hashes=report['inputs'], source_unchanged=True, release_allowed=False,
                  erc=checks['erc'], drc=checks['drc'], mapped_symbol_pins=functions['mapped_symbol_pins'],
                  pin_mismatches=functions['mismatches'], functions=functions['functions'],
                  packages={k:v['counts'] for k,v in checks.items() if k.startswith('package_')},
                  return_limits=projections['limits'], references=projections['references'])
    nets = projections['results']
    output['transition_summary'] = dict(Counter(t['status'] for row in nets.values() for t in row['transitions']))
    output['signals'] = {}
    for n, row in nets.items():
        layers = {}
        for layer, metrics in row['layers'].items():
            layers[layer] = dict(center_mm=metrics['center_mm'], uncovered_mm=metrics['uncovered_mm'],
                                 longest_piece=max(metrics['gaps'], key=lambda g:g['mm'], default=None))
        output['signals'][n] = dict(layers=layers, issues=row['issues'], transitions=row['transitions'])
    return output


if __name__ == '__main__':
    print(json.dumps(summarize(Path(sys.argv[1])), indent=2, sort_keys=True))
