#!/usr/bin/env python3
"""Real bounded counter with optional historical off-by-one defect for reproduction."""
import argparse
import json


def execute(schedule, buggy=False):
    value = 0
    events = []
    for seq, action in enumerate(['Init', *schedule]):
        if action == 'Increment':
            if value < 2 or (buggy and value == 2):
                value += 1
            else:
                raise ValueError('counter full')
        elif action == 'Decrement':
            if value == 0:
                raise ValueError('counter empty')
            value -= 1
        elif action != 'Init':
            raise ValueError(action)
        events.append(dict(seq=seq, action=action, state=dict(value=value, last=action),
                           operation=f'op-{seq}', thread='main', outcome='ok', params={}))
    return events


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--buggy', action='store_true')
    parser.add_argument('--schedule')
    args = parser.parse_args()
    schedule = json.loads(args.schedule) if args.schedule else ['Increment', 'Increment', 'Decrement', 'Decrement']
    for event in execute(schedule, args.buggy):
        print(json.dumps(event))
