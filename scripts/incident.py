"""Bind incident scope to review and locate contract violations on TLC witnesses."""
import hashlib
import json
from common import digest, read_json


def scope_digest(manifest, base, check):
    approved = manifest['accepted']
    scope = check.get('scope', 'spec.md')
    if scope != 'spec.md' and scope not in manifest['inputs']:
        raise ValueError('Declare the incident scope note in manifest.inputs')
    contracts = check.get('state_contracts', {})
    if not isinstance(contracts, dict) or any(
        name == 'NoIncidentMatch' or name not in approved['properties'] or not isinstance(why, str) or not why.strip()
        for name, why in contracts.items()
    ):
        raise ValueError('Each incident state contract needs an accepted property and its requirement')
    # As in the search snapshot, include sibling TLA+ modules imported by the case.
    root = base.resolve()
    directory = (root / check['spec']).resolve().parent
    if not directory.is_relative_to(root):
        raise ValueError('Incident scope files must be project artifacts')
    files = {scope, manifest['model'], check['spec'], check['config'], manifest['audits']['dependencies']}
    files.update(str(p.relative_to(root)) for p in directory.glob('*.tla'))
    hashes = {}
    for name in files:
        path = (root / name).resolve()
        if not path.is_relative_to(root):
            raise ValueError('Incident scope files must be project artifacts')
        hashes[name] = digest(path)
    if approved['review']['sha256'] in (hashes[scope], approved['spec_sha256']):
        raise ValueError("Record the user's actual approval separately from the incident scope text")
    reviewed = dict(scope=scope, model=manifest['model'], spec=check['spec'], config=check['config'],
                    contracts=contracts, source_files=sorted(manifest['source']['files']),
                    actions=sorted(manifest['required_actions']), files=hashes)
    return hashlib.sha256(json.dumps(reviewed, sort_keys=True).encode()).hexdigest()


def first_divergence(witness, contracts, temporal):
    """TLC state numbers refer to this witness; a contract breach alone cannot establish its cause."""
    if not contracts and not temporal:
        return {'reason': 'No state contract was supplied for this search.'}
    trace = read_json(witness)['counterexample']
    cycle = {}
    if temporal:
        for before, _, after in trace['action']:
            if after[0] <= before[0]:
                cycle = dict(cycle_from=before[0], cycle_to=after[0])
                break
    if contracts:
        states = sorted(trace['state'], key=lambda state: state[0])
        if not states:
            return dict(reason='The witness contains no states.', **cycle)
        for expected, (number, state) in enumerate(states, 1):
            observed = state.get('fvContracts')
            if number != expected or not isinstance(observed, dict) or any(
                not isinstance(observed.get(name), bool) for name in contracts
            ):
                return dict(reason=f'Missing state or Boolean contract value at witness state {expected}.', **cycle)
            broken = {name: why for name, why in contracts.items() if not observed[name]}
            if broken:
                return dict(previous_state=number - 1 if number > 1 else None, state=number, contracts=broken, **cycle)
    if temporal:
        return dict(reason='Inspect the outstanding progress obligation and fairness in the temporal witness.', **cycle)
    return {'reason': 'The reviewed state contracts held throughout this witness.'}
