"""Run native checks, interface assertions and reference projections on a new copy."""
import argparse
from collections import Counter
import json
from pathlib import Path
import shutil
import subprocess
from function_review import check, package_escape
from return_path import review
from routing_plan import sha


def snapshot(root):
    return {str(p.relative_to(root)): sha(p) for p in sorted(root.rglob('*.kicad_*'))
            if p.is_file()}


def run(project, config, output):
    import pcbnew as k
    project = project.resolve()
    root = project.parent
    if (project.suffix != '.kicad_pro' or not project.is_file()
            or output.resolve().is_relative_to(root) or output.exists()
            or any(p.is_symlink() for p in root.rglob('*'))):
        raise ValueError('use an isolated project without symlinks and a new external output')
    before = snapshot(root)
    cfg = json.loads(config.read_text(encoding='utf8'))
    output.mkdir(parents=True)
    copy = output/'source'
    shutil.copytree(root, copy, ignore=shutil.ignore_patterns('.git'))
    board = copy/project.with_suffix('.kicad_pcb').name
    sheet = copy/project.with_suffix('.kicad_sch').name
    data = dict(release_allowed=False, kicad=k.Version(), inputs=before, config_sha256=sha(config),
                failures={}, checks={})

    def cli(name, *args):
        cmd = ['kicad-cli', *map(str,args), '-o', str(output/name)]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        (output/(name+'.log')).write_text(r.stdout+r.stderr, encoding='utf8')
        if r.returncode or not (output/name).is_file():
            raise ValueError(f'{name}: inspect log')

    def stage(name, action):
        try:
            data['checks'][name] = action()
        except (ValueError, RuntimeError, AttributeError, KeyError, TypeError, OSError,
                ImportError, subprocess.SubprocessError, SyntaxError) as e:
            data['failures'][name] = str(e)
        data['source_unchanged'] = snapshot(root) == before
        (output/'review.json').write_text(json.dumps(data, indent=2), encoding='utf8')

    def diagnose(kind, target):
        is_board = kind == 'pcb'
        opt = ['--refill-zones','--save-board','--schematic-parity'] if is_board else []
        name = kind+'.json'
        cli(name, kind, 'drc' if is_board else 'erc', '--format','json', '--severity-all', *opt, target)
        raw = json.loads((output/name).read_text())
        rows = ({key: raw[key] for key in ('violations','unconnected_items','schematic_parity')}
                if is_board else {'erc': [v for s in raw['sheets'] for v in s['violations']]})
        return {key: dict(Counter(('excluded_' if v.get('excluded') else '')+v['severity'] for v in group)) for key, group in rows.items()}

    def functions():
        cli('pins.xml', 'sch','export','netlist','--format','kicadxml',sheet)
        return check(k.LoadBoard(str(board)), output/'pins.xml', cfg['functions'])

    stage('erc', lambda: diagnose('sch', sheet))
    stage('drc', lambda: diagnose('pcb', board))
    stage('functions', functions)
    for ref in cfg.get("packages", []):
        stage("package_"+ref, lambda: package_escape(k.LoadBoard(str(board)), ref))
    if 'drc' in data['checks']:
        stage('return', lambda: review(k.LoadBoard(str(board)), cfg))
    return data


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('project', 'config', 'output'):
        p.add_argument(arg, type=Path)
    args = p.parse_args()
    r = run(args.project, args.config, args.output)
    if r['failures'] or not r['source_unchanged']:
        return 2
    c = r['checks']
    f = c['functions']
    return int(any(any(group.values()) for kind in ['erc','drc'] for group in c[kind].values())
               or any(v['counts'].get('unresolved') for key, v in c.items() if key.startswith('package_'))
               or f['mismatches'] or f['schematic_only'] or f['board_only']
               or any(v['findings'] for v in f['functions'].values())
               or any(row['issues'] or any(m['gaps'] for m in row['layers'].values())
                      or any(t['status'] not in ('same_component','stitch_candidate')
                             for t in row['transitions']) for row in c['return']['results'].values()))


if __name__ == '__main__':
    raise SystemExit(main())
