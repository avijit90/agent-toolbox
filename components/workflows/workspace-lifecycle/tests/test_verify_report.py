"""Calibrated reports and planted defects. No live agent or model is invoked."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parent.parent / 'scripts/verify_report.py'
spec = importlib.util.spec_from_file_location('verify_report', SCRIPT)
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)
DEFAULT_INPUT = object()


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='workspace-report-')
        self.addCleanup(self.temp.cleanup)
        self.tmp = Path(self.temp.name)
        self.repo = self.make_repo('api')
        self.roots = {'api': self.repo}
        self.report = {
            'schema': 1, 'mode': 'update', 'outcome': 'complete',
            'scope': [{'repo': 'api', 'revision': self.git(self.repo, 'rev-parse', 'HEAD'), 'path': str(self.repo)}],
            'artifacts': [{'repo': 'api', 'owner': 'api', 'path': path, 'kind': kind, 'action': 'observed',
                           'evidence': ['source.py:1 and fixture inspection']} for path, kind in
                          (('README.md', 'entry'), ('docs/INDEX.md', 'index'), ('docs/conventions.md', 'convention'))],
            'checks': [{'id': 'navigation', 'repo': 'api', 'status': 'passed', 'required': True,
                        'evidence': ['README to INDEX to conventions walkthrough']}],
            'findings': [],
            'rubric': {name: {'score': 3, 'evidence': ['scoped assessment of ' + name]} for name in checker.DIMENSIONS},
            'review': {'independence': 'independent', 'reviewer': 'execution-review-2',
                       'implementation_author': 'execution-write-1', 'evidence': ['independent review packet']},
        }
        self.before = self.snapshot_file()
        self.plan = self.mode_plan_file()

    def git(self, root, *args):
        env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
        env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull)
        p = subprocess.run(['git', '-C', str(root), *args], env=env, capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        return p.stdout.strip()

    def make_repo(self, name):
        root = self.tmp / name
        (root / 'docs').mkdir(parents=True)
        for path, text in {'README.md': '# Service\n\n[Docs](docs/INDEX.md)\n',
                           'docs/INDEX.md': '# Docs\n\n[Rules](conventions.md)\n',
                           'docs/conventions.md': '# Rules for ' + name + '\n\nValidate IDs at entry.\n',
                           'source.py': 'def valid(value):\n    return bool(value.strip())\n'}.items():
            (root / path).write_text(text)
        self.git(root, 'init', '-q', '-b', 'main')
        self.git(root, 'add', '-A')
        self.git(root, '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid', 'commit', '-qm', 'initial')
        return root

    def validate(self, report=None, roots=None, baseline=DEFAULT_INPUT, setup_plan=None, mode_plan=DEFAULT_INPUT):
        report = self.report if report is None else report
        roots = self.roots if roots is None else roots
        planned_mode = report.get('mode') in ('update', 'discover')
        return checker.validate(report, roots,
                                (self.before if planned_mode and roots else None) if baseline is DEFAULT_INPUT else baseline,
                                setup_plan, (self.plan if planned_mode else None) if mode_plan is DEFAULT_INPUT else mode_plan)

    def codes(self, report=None, roots=None, baseline=DEFAULT_INPUT, setup_plan=None, mode_plan=DEFAULT_INPUT):
        return {e['code'] for e in self.validate(report, roots, baseline, setup_plan, mode_plan)['errors']}

    def mode_plan_file(self, paths=(), proof='source'):
        mode = self.report['mode']
        repos = {entry['repo']: entry['revision'] for entry in self.report['scope']}
        item = {'id': 'fixture-check', 'proof': proof}
        if mode == 'update':
            item.update(repo='api', subject='Fixture docs', basis='Changed docs in the fixture', paths=list(paths))
        else:
            item.update(repos=list(repos), question='What validates a request?')
        plan = self.tmp / 'mode-plan.json'
        plan.write_text(json.dumps({'schema': 1, 'mode': mode, 'repos': repos, 'items': [item]}))
        self.report['mode_coverage'] = [{'id': item['id'], 'status': 'passed', 'proof': proof,
                                         'evidence': ['Independently checked source and requested behavior']}]
        return plan

    def snapshot_file(self):
        path = self.tmp / 'before.json'
        path.write_text(json.dumps(checker.snapshot(self.roots)))
        return path

    def setup_fixture(self, workspace=False):
        self.report['mode'] = 'setup'
        self.report.pop('mode_coverage', None)
        self.report['artifacts'] = []
        self.report['setup_coverage'] = []
        plan = {'schema': 1, 'workspace': None, 'requirements': []}
        families = {
            'readme': ('README.md', 'entry'), 'agents': ('AGENTS.md', 'entry'), 'claude': ('CLAUDE.md', 'entry'),
            'glossary': ('docs/language/GLOSSARY.md', 'glossary'), 'adr': ('docs/adr/0001-choice.md', 'adr'),
            'conventions': ('docs/conventions.md', 'convention'),
        }
        self.setup_family_artifacts('api', plan, {**families,
            'c3': ('docs/arch/components.md', 'architecture'), 'c4': ('docs/arch/code.md', 'architecture'),
            'features': ('docs/features/request.md', 'feature'),
        })
        if workspace:
            project = self.tmp / 'workspace'
            project.mkdir()
            self.git(project, 'init', '-q', '-b', 'main')
            self.roots['workspace'] = project
            self.report['scope'].append({'repo': 'workspace', 'path': str(project), 'revision': 'unborn'})
            self.report['checks'].append({'id': 'navigation', 'repo': 'workspace', 'status': 'passed', 'required': True,
                                          'evidence': ['Resolved instructions and owning repo docs']})
            plan['workspace'] = 'workspace'
            self.setup_family_artifacts('workspace', plan, {**families,
                'c1': ('docs/arch/context.md', 'architecture'), 'c2': ('docs/arch/containers.md', 'architecture'),
                'journeys': ('docs/journeys/receive.md', 'journey'),
                'metadata': ('.workspace/repos.json', 'metadata'),
            })
            for path, text in {
                '.workspace/repos.json': '{"schema":1,"workspace":"workspace","repos":[{"id":"api","path":"../api"}]}\n',
                '.workspace/scaffold.json': '{"schema":1,"facts":{}}\n',
                '.gitignore': '.workspace/local.json\n.workspace/runs/\n',
            }.items():
                (project / path).write_text(text)
            plan['requirements'][-1]['paths'].append('.workspace/scaffold.json')
            self.report['artifacts'].append({'repo': 'workspace', 'owner': 'workspace', 'path': '.workspace/scaffold.json',
                                             'kind': 'metadata', 'action': 'created', 'evidence': ['scaffold inspected']})
        return plan

    def setup_family_artifacts(self, repo, plan, families):
        for family, (rel, kind) in families.items():
            target = self.roots[repo] / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            if rel == 'CLAUDE.md':
                target.write_text('@AGENTS.md\n')
            elif rel != 'README.md' or not target.is_file():
                target.write_text(f'# {repo} {family}\n\n{repo} evidence about {family}.\n')
            plan['requirements'].append({'repo': repo, 'kind': family, 'paths': [rel]})
            self.report['setup_coverage'].append({'repo': repo, 'kind': family, 'status': 'passed',
                                                 'evidence': [f'checked {repo}:{rel}']})
            artifact = {'repo': repo, 'owner': repo, 'path': rel, 'kind': kind, 'action': 'created',
                        'evidence': [f'source inspection for {rel}']}
            if kind == 'adr':
                artifact['decision'] = {'agreement': 'proposed', 'rationale': 'unknown'}
            self.report['artifacts'].append(artifact)

    def setup_plan_file(self, plan, path=None):
        path = path or self.tmp / 'setup-plan.json'
        path.write_text(json.dumps(plan))
        return path

    def baseline(self):
        self.report['mode'] = 'discover'
        for artifact in self.report['artifacts']:
            artifact['action'] = 'observed'
        self.plan = self.mode_plan_file()
        return self.snapshot_file()

    def test_complete_report_passes_without_mutating_sources(self):
        before = checker.snapshot(self.roots)
        result = self.validate()
        self.assertTrue(result['valid'], result)
        self.assertEqual(result['coverage'], 'filesystem+snapshot')
        self.assertEqual(checker.snapshot(self.roots), before)

    def test_setup_requires_separate_plan_and_checks_unborn_workspace_without_commit(self):
        plan = self.setup_fixture(workspace=True)
        before = checker.snapshot(self.roots)
        self.assertEqual(before['repos']['workspace']['revision'], 'unborn')
        self.assertIn('setup-coverage', self.codes())
        result = self.validate(setup_plan=self.setup_plan_file(plan))
        self.assertTrue(result['valid'], result)
        self.assertEqual(checker.snapshot(self.roots), before)

    def test_setup_requires_mandatory_family_in_plan_and_report(self):
        plan = self.setup_fixture()
        rows = self.report['setup_coverage']
        rows.pop()
        self.assertIn('setup-coverage', self.codes(setup_plan=self.setup_plan_file(plan)))
        plan['requirements'].pop()
        self.assertIn('setup-coverage', self.codes(setup_plan=self.setup_plan_file(plan)))

    def test_setup_requires_real_substantive_files_not_indexes_or_undeclared_paths(self):
        plan = self.setup_fixture()
        path = self.setup_plan_file(plan)
        feature = self.report['artifacts'].pop()
        self.assertIn('setup-coverage', self.codes(setup_plan=path))
        self.report['artifacts'].append(feature)
        for action in ('proposed', 'retired'):
            with self.subTest(action=action):
                feature['action'] = action
                self.assertIn('setup-coverage', self.codes(setup_plan=path))
        feature.update(action='created', kind='index', path='docs/features/INDEX.md')
        plan['requirements'][-1]['paths'] = [feature['path']]
        (self.repo / feature['path']).write_text('# Feature index\n\n[Request](request.md)\n')
        self.assertIn('setup-coverage', self.codes(setup_plan=self.setup_plan_file(plan)))

    def test_setup_rejects_wrong_kind_empty_files_and_scaffold_placeholders(self):
        plan = self.setup_fixture()
        path = self.setup_plan_file(plan)
        feature = self.report['artifacts'][-1]
        feature['kind'] = 'implementation'
        self.assertIn('setup-coverage', self.codes(setup_plan=path))
        feature['kind'] = 'feature'
        for content in ('  \n', '# Request\n<!-- Notes for writer only. -->\n', '# Request\n\nTODO(workspace-repo): find the evidence.\n'):
            with self.subTest(content=content):
                (self.repo / feature['path']).write_text(content)
                self.assertIn('setup-coverage', self.codes(setup_plan=path))

    def test_setup_accepts_existing_claude_symlink_but_rejects_unrelated_instructions(self):
        path = self.setup_plan_file(self.setup_fixture())
        claude = self.repo / 'CLAUDE.md'
        claude.write_text('# Unrelated Claude instructions\n')
        self.assertIn('setup-coverage', self.codes(setup_plan=path))
        claude.unlink()
        claude.symlink_to('AGENTS.md')
        result = self.validate(setup_plan=path)
        self.assertTrue(result['valid'], result)

    def test_setup_partial_reports_honest_gap_and_requires_independent_review_to_complete(self):
        plan = self.setup_fixture()
        path = self.setup_plan_file(plan)
        self.report['review'].update(independence='self-review', independence_required=False)
        self.assertIn('independence', self.codes(setup_plan=path))
        coverage = self.report['setup_coverage'][-1]
        coverage.update(status='unverified', evidence=['Fixtures for these claims are unavailable'])
        self.assertIn('setup-coverage', self.codes(setup_plan=path))
        self.report['outcome'] = 'partial'
        self.report['artifacts'].pop()
        plan['requirements'][-1]['paths'] = []
        result = self.validate(setup_plan=self.setup_plan_file(plan))
        self.assertTrue(result['valid'], result)
        self.assertEqual(result['outcome'], 'partial')

    def test_setup_rejects_plan_inside_targets_and_wrong_scope(self):
        plan = self.setup_fixture(workspace=True)
        path = self.setup_plan_file(plan, self.repo / 'plan.json')
        self.assertIn('setup-coverage', self.codes(setup_plan=path))
        plan['workspace'] = None
        self.assertIn('setup-coverage', self.codes(setup_plan=self.setup_plan_file(plan)))

    def test_setup_cannot_skip_child_coverage_by_calling_a_lone_repo_the_workspace(self):
        plan = self.setup_fixture(workspace=True)
        for key in ('scope', 'checks', 'artifacts', 'setup_coverage'):
            self.report[key] = [row for row in self.report[key] if row['repo'] == 'workspace']
        plan['requirements'] = [row for row in plan['requirements'] if row['repo'] == 'workspace']
        path = self.setup_plan_file(plan)
        result = self.validate(roots={'workspace': self.roots['workspace']}, setup_plan=path)
        self.assertEqual([error['code'] for error in result['errors']], ['setup-coverage'])
        self.assertIn('at least one scoped child', result['errors'][0]['message'])
        self.report['outcome'] = 'partial'
        result = self.validate(roots={'workspace': self.roots['workspace']}, setup_plan=path)
        self.assertTrue(result['valid'], result)

    def test_setup_requires_workspace_manifest_with_every_scoped_child(self):
        path = self.setup_plan_file(self.setup_fixture(workspace=True))
        manifest = self.roots['workspace'] / '.workspace/repos.json'
        actual = json.loads(manifest.read_text())
        for data in ([], {'schema': True, 'repos': []}, {'schema': 1, 'repos': [{'id': []}]},
                     {'schema': 1, 'repos': [{'id': 'unrelated', 'path': '../other'}]}):
            with self.subTest(data=data):
                manifest.write_text(json.dumps(data))
                self.assertIn('setup-coverage', self.codes(setup_plan=path))
        actual['repos'].append({'id': 'unrelated', 'path': '../other'})
        manifest.write_text(json.dumps(actual))
        result = self.validate(setup_plan=path)
        self.assertTrue(result['valid'], result)

    def test_setup_allows_text_diagram_and_existing_architecture_index(self):
        plan = self.setup_fixture()
        components = next(row for row in plan['requirements'] if row['kind'] == 'c3')
        artifact = next(item for item in self.report['artifacts'] if item['path'] == components['paths'][0])
        artifact['path'] = 'docs/arch/components.mmd'
        components['paths'] = [artifact['path'], 'docs/arch/index.md']
        (self.repo / artifact['path']).write_text('flowchart LR\n    ingress --> handler\n')
        (self.repo / 'docs/arch/index.md').write_text('# Existing architecture index\n\n[Component view](components.mmd)\n')
        self.report['artifacts'].append({'repo': 'api', 'owner': 'api', 'path': 'docs/arch/index.md', 'kind': 'index',
                                         'action': 'observed', 'evidence': ['existing architecture navigation']})
        result = self.validate(setup_plan=self.setup_plan_file(plan))
        self.assertTrue(result['valid'], result)

    def test_malformed_setup_rows_fail_without_raising(self):
        valid = self.setup_fixture()
        for field, values in {'repo': ([], {}), 'kind': ([], {}), 'paths': (None, [None], ['docs//duplicate.md'])}.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    plan = copy.deepcopy(valid)
                    plan['requirements'][0][field] = value
                    self.assertIn('setup-coverage', self.codes(setup_plan=self.setup_plan_file(plan)))
        self.report['setup_coverage'][0]['status'] = []
        self.assertIn('setup-coverage', self.codes(setup_plan=self.setup_plan_file(valid)))

    def test_setup_rejects_extra_or_unsupported_coverage_rows(self):
        plan = self.setup_fixture()
        path = self.setup_plan_file(plan)
        rows = self.report['setup_coverage']
        rows.append({'repo': 'api', 'kind': 'journeys', 'status': 'passed', 'evidence': ['extra unsupported claim']})
        self.assertIn('setup-coverage', self.codes(setup_plan=path))
        rows.pop()
        rows[-1]['evidence'] = []
        self.assertIn('setup-coverage', self.codes(setup_plan=path))

    def test_setup_cli_uses_distinct_plan_file(self):
        path = self.setup_plan_file(self.setup_fixture())
        report = self.tmp / 'report.json'
        report.write_text(json.dumps(self.report))
        command = [sys.executable, str(SCRIPT), 'check', str(report), '--repo-root', f'api={self.repo}', '--json']
        passed = subprocess.run(command + ['--setup-plan', str(path)], capture_output=True, text=True)
        self.assertEqual(passed.returncode, 0, passed.stdout + passed.stderr)
        rejected = subprocess.run(command + ['--setup-plan', str(report)], capture_output=True, text=True)
        self.assertEqual(rejected.returncode, 1, rejected.stdout + rejected.stderr)
        self.assertIn('separate files', rejected.stdout)

    def test_honest_partial_with_missing_capability_is_valid_not_complete(self):
        self.report['outcome'] = 'partial'
        self.report['checks'][0].update(status='unverified', evidence=['runtime unavailable'])
        self.report['rubric']['verification']['score'] = 2
        self.report['review'].update(independence='unavailable', reviewer='missing host capability')
        self.report['mode_coverage'][0].update(status='unverified', evidence=['No verified checkout or runtime'])
        result = self.validate(roots={})
        self.assertTrue(result['valid'], result)
        self.assertEqual(result['outcome'], 'partial')
        self.assertEqual(result['coverage'], 'report-only')
        self.assertTrue(result['warnings'])

    def test_workspace_configuration_is_metadata_not_markdown_navigation(self):
        directory = self.repo / '.workspace'
        directory.mkdir()
        (directory / 'repos.json').write_text('{"schema":1,"repos":[]}\n')
        (directory / 'scaffold.json').write_text('{"schema":1,"facts":{}}\n')
        (self.repo / '.gitignore').write_text('.workspace/local.json\n.workspace/runs/\n# [glob](not-a-markdown-link)\n')
        for path in ('.workspace/repos.json', '.workspace/scaffold.json', '.gitignore'):
            self.report['artifacts'].append({'repo': 'api', 'owner': 'api', 'path': path,
                'kind': 'metadata', 'action': 'created', 'evidence': ['workspace metadata inspection']})
        self.plan = self.mode_plan_file(('.workspace/repos.json', '.workspace/scaffold.json', '.gitignore'))
        self.assertTrue(self.validate()['valid'], self.validate())

    def test_per_dimension_gate_prevents_average_score_laundering(self):
        for dimension in self.report['rubric'].values():
            dimension['score'] = 4
        self.report['rubric']['verification']['score'] = 1
        self.assertIn('rubric-gate', self.codes())

    def test_invalid_numeric_scores_and_missing_evidence_fail(self):
        for value in (True, 3.0, float('nan'), float('inf'), '4', None, 5, -1):
            with self.subTest(value=value):
                report = copy.deepcopy(self.report)
                report['rubric']['ownership']['score'] = value
                self.assertIn('score', self.codes(report))
        self.report['rubric']['evidence']['evidence'] = []
        self.assertIn('evidence', self.codes())

    def test_failed_and_unverified_required_checks_block_complete(self):
        for status in ('failed', 'unverified'):
            self.report['checks'][0]['status'] = status
            self.assertIn('required-check', self.codes())
        self.report['checks'][0].update(status='passed', required=False)
        self.assertIn('required-check', self.codes())

    def test_unresolved_major_blocks_complete(self):
        self.report['findings'] = [{'severity': 'major', 'category': 'ownership', 'evidence': ['duplicated fact'],
                                    'action': 'keep one owner and link', 'resolved': False}]
        self.assertIn('unresolved-finding', self.codes())
        self.report['findings'][0]['resolved'] = True
        self.assertTrue(self.validate()['valid'])

    def test_review_identity_and_capability_are_not_role_labels(self):
        self.report['review']['reviewer'] = self.report['review']['implementation_author']
        self.assertIn('independence', self.codes())
        self.report['review'].update(reviewer='verifier', implementation_author='implementer')
        self.assertIn('independence', self.codes())
        for status in ('self-review', 'unavailable'):
            self.report['review'].update(independence=status, reviewer='execution-review-2')
            self.assertIn('independence', self.codes())

    def test_explicit_authorized_self_review_cannot_claim_complete(self):
        self.report['review'].update(independence='self-review', independence_required=False,
                                    reviewer='execution-write-1', evidence=['user explicitly authorized scoped self-review'])
        self.assertIn('independence', self.codes())
        self.report['outcome'] = 'partial'
        self.assertTrue(self.validate()['valid'])

    def test_complete_requires_actual_scoped_roots_and_current_revision(self):
        self.assertIn('filesystem-scope', self.codes(roots={}))
        self.report['scope'][0]['path'] = str(self.tmp)
        self.assertIn('ownership', self.codes())
        self.report['scope'][0].update(path=str(self.repo), revision='wrong-revision')
        self.assertIn('revision', self.codes())

    def test_owner_and_stable_fact_identity_are_unique(self):
        self.report['artifacts'][0]['owner'] = 'workspace'
        self.assertIn('ownership', self.codes())
        self.report['artifacts'][0]['owner'] = 'api'
        self.report['artifacts'][1]['canonical_id'] = 'same-fact'
        self.report['artifacts'][2]['canonical_id'] = 'same-fact'
        self.assertIn('duplicate-ownership', self.codes())

    def test_path_traversal_absolute_paths_and_symlink_escape_fail(self):
        for path in ('../README.md', '/etc/passwd', '~/notes', 'C:\\notes.md', 'docs\\INDEX.md'):
            with self.subTest(path=path):
                report = copy.deepcopy(self.report)
                report['artifacts'][0]['path'] = path
                self.assertIn('path', self.codes(report))
        outside = self.tmp / 'outside.md'
        outside.write_text('outside')
        (self.repo / 'docs/escape.md').symlink_to(outside)
        self.report['artifacts'][2]['path'] = 'docs/escape.md'
        self.assertIn('filesystem', self.codes())

    def test_INDEX_policy_respects_historical_user_owned_README(self):
        (self.repo / 'docs/README.md').write_text('# Old navigation\n')
        self.report['artifacts'][1]['path'] = 'docs/README.md'
        self.report['artifacts'][1]['action'] = 'created'
        self.assertIn('index-name', self.codes())
        self.report['artifacts'][1]['action'] = 'preserved'
        self.before = self.snapshot_file()
        self.assertTrue(self.validate()['valid'])
        self.report['artifacts'].append({'repo': 'api', 'owner': 'api', 'path': 'docs/INDEX.md', 'kind': 'index',
                                         'action': 'created', 'evidence': ['new navigation']})
        self.assertIn('duplicate-index', self.codes())

    def test_local_links_check_targets_and_do_not_require_sibling_checkout(self):
        index = self.repo / 'docs/INDEX.md'
        self.plan = self.mode_plan_file(('docs/INDEX.md',))
        self.report['artifacts'][1]['action'] = 'updated'
        index.write_text('[Missing](absent.md)\n')
        self.assertIn('broken-link', self.codes())
        index.write_text('[Workspace](../../workspace/AGENTS.md)\n')
        self.assertIn('cross-repo-link', self.codes())
        index.write_text('# Index\n\n```md\n[Example](not-a-real-file.md)\n```\n')
        self.assertTrue(self.validate()['valid'])

    def test_canonical_references_validate_scope_and_file_existence(self):
        self.report['artifacts'][0]['references'] = [{'repo': 'api', 'path': 'missing.md'}]
        self.assertIn('broken-reference', self.codes())
        self.report['artifacts'][0]['references'] = [{'repo': 'unavailable', 'path': 'docs/INDEX.md'}]
        self.assertIn('ownership', self.codes())

    def test_duplicate_substantive_documents_across_repos_fail(self):
        worker = self.make_repo('worker')
        self.roots['worker'] = worker
        self.report['scope'].append({'repo': 'worker', 'path': str(worker), 'revision': self.git(worker, 'rev-parse', 'HEAD')})
        self.report['checks'].append({'id': 'navigation', 'repo': 'worker', 'status': 'passed', 'required': True, 'evidence': ['worker review']})
        (worker / 'docs/conventions.md').write_bytes((self.repo / 'docs/conventions.md').read_bytes())
        self.report['artifacts'].append({'repo': 'worker', 'owner': 'worker', 'path': 'docs/conventions.md', 'kind': 'convention',
                                         'action': 'created', 'evidence': ['copy']})
        self.assertIn('duplicate-ownership', self.codes())

    def test_accepted_ADR_requires_known_rationale_and_agreement_evidence(self):
        (self.repo / 'docs/decision.md').write_text('# Decision\n\nStatus: proposed\n')
        adr = {'repo': 'api', 'owner': 'api', 'path': 'docs/decision.md', 'kind': 'adr', 'action': 'created',
               'evidence': ['record exists'], 'decision': {'agreement': 'accepted', 'rationale': 'inferred', 'evidence': []}}
        self.report['artifacts'].append(adr)
        self.plan = self.mode_plan_file(('docs/decision.md',))
        self.assertIn('unsupported-decision', self.codes())
        adr['decision'] = {'agreement': 'accepted', 'rationale': 'known', 'evidence': ['claimed resolution']}
        self.assertIn('unsupported-decision', self.codes())
        adr['decision'] = {'agreement': 'proposed', 'rationale': 'unknown'}
        self.assertTrue(self.validate()['valid'])

    def test_metadata_portability_and_ignore_tracking_rules(self):
        folder = self.repo / '.workspace'
        folder.mkdir()
        (self.repo / '.gitignore').write_text('.workspace/local.json\n')
        (folder / 'repos.json').write_text(json.dumps({'repos': [{'path': '/home/user/personal'}]}))
        self.assertIn('portability', self.codes())
        (folder / 'repos.json').write_text(json.dumps({'repos': [{'path': '../api'}]}))
        (folder / 'local.json').write_text(json.dumps({'repos': {'api': {'path': '/home/user/personal'}}}))
        self.before = self.snapshot_file()
        self.assertTrue(self.validate()['valid'])
        self.git(self.repo, 'add', '-f', '.workspace/local.json')
        self.assertIn('portability', self.codes())

    def test_historical_accepted_status_and_unknown_rationale_remain_separate(self):
        (self.repo / 'docs/history.md').write_text('# Historical choice\n\nStatus: accepted\n\nNo rationale was retained.\n')
        artifact = {'repo': 'api', 'owner': 'api', 'path': 'docs/history.md', 'kind': 'adr',
                    'action': 'observed', 'evidence': ['existing historical record'],
                    'decision': {'agreement': 'accepted', 'rationale': 'unknown', 'evidence': ['docs/history.md:3 records accepted status; reason absent']}}
        self.report['artifacts'].append(artifact)
        self.before = self.snapshot_file()
        self.report['outcome'] = 'partial'
        self.assertTrue(self.validate()['valid'], self.validate())
        artifact['action'] = 'created'
        self.assertIn('unsupported-decision', self.codes())

    def test_deprecated_ADR_is_preserved_and_cannot_be_reported_as_accepted(self):
        (self.repo / 'docs/history.md').write_text('# Old choice\n\nStatus: deprecated\n')
        artifact = {'repo': 'api', 'owner': 'api', 'path': 'docs/history.md', 'kind': 'adr',
                    'action': 'preserved', 'evidence': ['existing status'],
                    'decision': {'agreement': 'deprecated', 'rationale': 'unknown'}}
        self.report['artifacts'].append(artifact)
        self.before = self.snapshot_file()
        self.assertTrue(self.validate()['valid'], self.validate())
        artifact['decision'] = {'agreement': 'accepted', 'rationale': 'known', 'evidence': ['unsupported claim']}
        self.assertIn('unsupported-decision', self.codes())

    def test_snapshot_traversal_errors_cannot_hide_changed_ignored_files(self):
        baseline = self.baseline()
        def unreadable_walk(root, **options):
            callback = options.get('onerror')
            if callback:
                callback(PermissionError(13, 'permission denied', str(root / 'ignored-private')))
            return iter(())
        with patch.object(checker.os, 'walk', side_effect=unreadable_walk):
            with self.assertRaises(checker.InputError):
                checker.snapshot(self.roots)
            self.assertIn('snapshot', self.codes(baseline=baseline))

    def test_ignoring_whole_workspace_folder_hides_shared_metadata(self):
        (self.repo / '.workspace').mkdir()
        (self.repo / '.workspace/repos.json').write_text('{"repos":[]}')
        (self.repo / '.gitignore').write_text('.workspace/\n')
        self.assertIn('portability', self.codes())

    def test_snapshot_preserves_dirty_and_untracked_state_without_contents(self):
        (self.repo / 'source.py').write_text('# existing dirty source\n')
        secret = 'PRIVATE_TEXT_DO_NOT_SERIALIZE'
        (self.repo / 'personal-note.txt').write_text(secret)
        baseline = self.baseline()
        self.assertNotIn(secret, baseline.read_text())
        index = (self.repo / '.git/index').read_bytes()
        result = self.validate(baseline=baseline)
        self.assertTrue(result['valid'], result)
        self.assertEqual((self.repo / '.git/index').read_bytes(), index)
        self.assertEqual(result['coverage'], 'filesystem+snapshot')
        (self.repo / 'source.py').write_text('# changed but still dirty\n')
        self.assertIn('discovery-write', self.codes(baseline=baseline))

    def test_discovery_complete_needs_outside_baseline_and_cannot_claim_writes(self):
        baseline = self.baseline()
        self.assertIn('snapshot', self.codes(baseline=None))
        self.report['artifacts'][0]['action'] = 'updated'
        self.assertIn('discovery-write', self.codes(baseline=baseline))
        self.report['artifacts'][0]['action'] = 'observed'
        inside = self.repo / 'before.json'
        inside.write_bytes(baseline.read_bytes())
        self.assertIn('snapshot', self.codes(baseline=inside))

    def test_discovery_detects_new_files_and_permission_changes(self):
        baseline = self.baseline()
        (self.repo / 'new-script.py').write_text('pass\n')
        self.assertIn('discovery-write', self.codes(baseline=baseline))
        (self.repo / 'new-script.py').unlink()
        (self.repo / 'empty-generated-directory').mkdir()
        self.assertIn('discovery-write', self.codes(baseline=baseline))
        (self.repo / 'empty-generated-directory').rmdir()
        (self.repo / 'README.md').chmod(0o600)
        self.assertIn('discovery-write', self.codes(baseline=baseline))

    def test_discovery_requires_a_result_for_every_planned_question(self):
        baseline = self.baseline()
        self.report['artifacts'] = []
        self.report['mode_coverage'] = []
        self.assertIn('mode-coverage', self.codes(baseline=baseline))
        self.assertIn('mode-coverage', self.codes(baseline=baseline, mode_plan=None))

    def test_discovery_requires_planned_runtime_proof(self):
        baseline = self.baseline()
        self.plan = self.mode_plan_file(proof='runtime')
        self.report['mode_coverage'][0]['proof'] = 'source'
        self.assertIn('mode-coverage', self.codes(baseline=baseline))
        self.report['mode_coverage'][0]['proof'] = 'runtime'
        self.assertTrue(self.validate(baseline=baseline)['valid'])

    def test_partial_discovery_checks_changed_staged_content_with_unchanged_status(self):
        path = self.repo / 'source.py'
        path.write_text('prior stage\n')
        self.git(self.repo, 'add', 'source.py')
        path.write_text('same worktree\n')
        status = self.git(self.repo, 'status', '--porcelain')
        baseline = self.baseline()
        content = self.tmp / 'new-stage'
        content.write_text('different stage\n')
        blob = self.git(self.repo, 'hash-object', '-w', str(content))
        self.git(self.repo, 'update-index', '--cacheinfo', f'100644,{blob},source.py')
        self.assertEqual(self.git(self.repo, 'status', '--porcelain'), status)
        self.report['outcome'] = 'partial'
        self.assertIn('discovery-write', self.codes(baseline=baseline))

    def test_update_rejects_unreported_source_edit_even_for_partial_report(self):
        (self.repo / 'source.py').write_text('unreported change\n')
        self.report['artifacts'] = []
        for outcome in ('complete', 'partial'):
            with self.subTest(outcome=outcome):
                self.report['outcome'] = outcome
                self.assertIn('update-write', self.codes())

    def test_update_reconciles_actual_declared_and_planned_paths(self):
        self.plan = self.mode_plan_file(('docs/INDEX.md', 'docs/nested/note.md'))
        index = self.report['artifacts'][1]
        index['action'] = 'updated'
        self.assertIn('update-write', self.codes())
        (self.repo / 'docs/INDEX.md').write_text('# Updated\n\n[Rules](conventions.md)\n')
        target = self.repo / 'docs/nested/note.md'
        target.parent.mkdir()
        target.write_text('# New note\n\nCurrent behavior.\n')
        self.assertIn('update-write', self.codes())
        self.report['artifacts'].append({'repo': 'api', 'owner': 'api', 'path': 'docs/nested/note.md',
                                         'kind': 'convention', 'action': 'created', 'evidence': ['fixture source']})
        result = self.validate()
        self.assertTrue(result['valid'], result)
        (target.parent / 'unplanned').mkdir()
        self.assertIn('update-write', self.codes())

    def test_update_rejects_staging_an_approved_doc_change(self):
        self.plan = self.mode_plan_file(('README.md',))
        self.report['artifacts'][0]['action'] = 'updated'
        (self.repo / 'README.md').write_text('# Current behavior\n')
        self.assertTrue(self.validate()['valid'])
        self.git(self.repo, 'add', 'README.md')
        self.assertIn('update-write', self.codes())

    def test_update_accepts_an_accounted_for_rename(self):
        self.plan = self.mode_plan_file(('docs/conventions.md', 'docs/renamed.md', 'docs/INDEX.md'))
        (self.repo / 'docs/conventions.md').rename(self.repo / 'docs/renamed.md')
        (self.repo / 'docs/INDEX.md').write_text('# Docs\n\n[Rules](renamed.md)\n')
        self.report['artifacts'][1]['action'] = 'updated'
        old = self.report['artifacts'].pop()
        self.report['artifacts'].append(dict(old, path='docs/renamed.md', action='renamed'))
        self.assertIn('update-write', self.codes())
        self.report['artifacts'].append(dict(old, action='retired'))
        result = self.validate()
        self.assertTrue(result['valid'], result)

    def test_missing_update_baseline_never_means_complete(self):
        self.assertIn('snapshot', self.codes(baseline=None))
        self.report['outcome'] = 'partial'
        self.report['mode_coverage'][0]['status'] = 'unverified'
        result = self.validate(baseline=None)
        self.assertTrue(result['valid'], result)
        self.assertIn('Preservation unverified', result['warnings'][0])

    def test_old_snapshot_without_index_cannot_substantiate_preservation(self):
        for mode in ('update', 'discover'):
            with self.subTest(mode=mode):
                self.report['mode'] = mode
                self.plan = self.mode_plan_file()
                original = checker.snapshot(self.roots)
                original['repos']['api'].pop('index_sha256')
                self.before.write_text(json.dumps(original))
                result = self.validate()
                self.assertFalse(result['valid'])
                self.assertIn('lacks file or Git index evidence', result['errors'][0]['message'])

    def test_snapshot_captures_separately_scoped_nested_repo_at_its_own_root(self):
        child = self.make_repo('api/nested')
        self.roots['nested'] = child
        original = checker.snapshot(self.roots)
        (child / 'README.md').write_text('# Nested change\n')
        current = checker.snapshot(self.roots)
        self.assertEqual(original['repos']['api'], current['repos']['api'])
        self.assertNotEqual(original['repos']['nested'], current['repos']['nested'])

    def test_confirmed_product_handoff_preserves_task_completion_without_resolving_defect(self):
        finding = {'severity': 'major', 'category': 'product-regression', 'resolved': False,
                   'evidence': ['The user-facing operation fails its existing fixture'],
                   'action': 'Refer the regression to the product owner'}
        self.report['findings'] = [finding]
        self.assertIn('unresolved-finding', self.codes())
        finding['disposition'] = 'handoff'
        self.assertTrue(self.validate()['valid'])
        self.report['mode_coverage'][0]['status'] = 'unverified'
        self.assertIn('mode-coverage', self.codes())
        finding['category'] = 'missing-proof'
        self.assertIn('finding-disposition', self.codes())

    def test_bad_mode_plan_and_coverage_rows_cannot_pass_or_crash(self):
        original = json.loads(self.plan.read_text())
        for field, value in (('repo', []), ('paths', ['docs/../README.md']), ('proof', []), ('id', {})):
            with self.subTest(field=field):
                plan = copy.deepcopy(original)
                plan['items'][0][field] = value
                self.plan.write_text(json.dumps(plan))
                self.assertIn('mode-coverage', self.codes())
        original['repos']['api'] = 'unrelated-head'
        self.plan.write_text(json.dumps(original))
        self.report['mode_coverage'].append(copy.deepcopy(self.report['mode_coverage'][0]))
        self.assertIn('mode-coverage', self.codes())
        inside = self.repo / 'plan.json'
        inside.write_text(json.dumps(original))
        self.assertIn('mode-coverage', self.codes(mode_plan=inside))

    def test_malformed_references_do_not_crash(self):
        for value in ([None], [{'repo': [], 'path': 'x'}], 'bad'):
            with self.subTest(value=value):
                self.report['artifacts'][0]['references'] = value
                self.assertFalse(self.validate()['valid'])

    def test_malformed_enum_types_fail_without_raising(self):
        for field in ('kind', 'action'):
            for value in ([], {}, True):
                with self.subTest(field=field, value=value):
                    report = copy.deepcopy(self.report)
                    report['mode'] = 'discover'
                    report['artifacts'][1][field] = value
                    self.assertFalse(self.validate(report)['valid'])
        self.report['findings'] = [{'severity': [], 'category': 'broken', 'action': 'review', 'resolved': False, 'evidence': ['source']}]
        self.assertFalse(self.validate()['valid'])

    def test_cli_rejects_non_JSON_nonfinite_and_nonobject_input(self):
        report = self.tmp / 'report.json'
        for text in ('not JSON', '{"score":NaN}', '{"schema":1,"schema":2}', '[]'):
            with self.subTest(text=text):
                report.write_text(text)
                result = subprocess.run([sys.executable, str(SCRIPT), 'check', str(report), '--json'], capture_output=True, text=True)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertFalse(json.loads(result.stdout)['valid'])
                self.assertNotIn('Traceback', result.stderr)

    def test_snapshot_bad_root_returns_structured_failure_without_traceback(self):
        result = subprocess.run([sys.executable, str(SCRIPT), 'snapshot', '--repo-root', f'api={self.tmp / "missing"}'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertFalse(json.loads(result.stdout)['valid'])
        self.assertNotIn('Traceback', result.stderr)

    def test_snapshot_and_check_CLI_work_from_elsewhere(self):
        result = subprocess.run([sys.executable, str(SCRIPT), 'snapshot', '--repo-root', f'api={self.repo}'], cwd=self.tmp, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        baseline = self.tmp / 'cli-before.json'
        baseline.write_text(result.stdout)
        self.report['mode'] = 'discover'
        for artifact in self.report['artifacts']:
            artifact['action'] = 'observed'
        report = self.tmp / 'cli-report.json'
        plan = self.mode_plan_file()
        report.write_text(json.dumps(self.report))
        result = subprocess.run([sys.executable, str(SCRIPT), 'check', str(report), '--repo-root', f'api={self.repo}', '--baseline', str(baseline), '--mode-plan', str(plan), '--json'], cwd=self.tmp, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(json.loads(result.stdout)['valid'])

    def test_update_CLI_requires_separate_plan_and_rejects_undeclared_edits(self):
        self.plan = self.mode_plan_file(('README.md',))
        self.report['artifacts'][0]['action'] = 'updated'
        (self.repo / 'README.md').write_text('# Current behavior\n')
        report = self.tmp / 'cli-report.json'
        report.write_text(json.dumps(self.report))
        commands = [sys.executable, str(SCRIPT), 'check', str(report), '--repo-root', f'api={self.repo}',
                    '--baseline', str(self.before), '--json']
        missing = subprocess.run(commands, capture_output=True, text=True)
        self.assertEqual(missing.returncode, 1, missing.stdout + missing.stderr)
        self.assertIn('mode-coverage', {error['code'] for error in json.loads(missing.stdout)['errors']})
        same_file = subprocess.run(commands + ['--mode-plan', str(report)], capture_output=True, text=True)
        self.assertEqual(same_file.returncode, 1, same_file.stdout + same_file.stderr)
        self.assertIn('separate files', same_file.stdout)
        commands += ['--mode-plan', str(self.plan)]
        result = subprocess.run(commands, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        (self.repo / 'source.py').write_text('unreported change\n')
        rejected = subprocess.run(commands, capture_output=True, text=True)
        self.assertEqual(rejected.returncode, 1, rejected.stdout + rejected.stderr)
        self.assertIn('update-write', {error['code'] for error in json.loads(rejected.stdout)['errors']})


if __name__ == '__main__':
    unittest.main()
