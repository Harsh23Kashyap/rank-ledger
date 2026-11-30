"""Validate exported personal notes against the published evidence identity."""
import argparse
import json
from pathlib import Path


def validate(packet, data):
    assert set(packet) == {'schema', 'source_sha256', 'protocol_sha256', 'reviews'}, 'Unexpected packet fields'
    assert packet['schema'] == 'rank-ledger-review-v1', 'Unknown schema'
    for field in ['source_sha256', 'protocol_sha256']:
        assert packet[field] == data[field], f'Stale {field}'
    assert isinstance(packet['reviews'], list), 'Reviews must be a list'
    ids = {row['id'] for row in data['cases']}
    seen = set()
    for row in packet['reviews']:
        assert set(row) == {'id', 'decision', 'note'}, 'Unexpected review fields'
        assert row['id'] in ids and row['id'] not in seen, 'Unknown or duplicate query'
        seen.add(row['id'])
        assert row['decision'] in {'unreviewed', 'inspect', 'retain', 'explained'}, 'Unknown decision'
        assert isinstance(row['note'], str) and len(row['note']) <= 2000, 'Invalid note'
    return {'passed': True, 'reviews': len(seen), 'scientific_scores_modified': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('packet', type=Path)
    parser.add_argument('--data', type=Path, default=Path(__file__).parent / 'dist/data.json')
    args = parser.parse_args()
    print(json.dumps(validate(json.loads(args.packet.read_text()), json.loads(args.data.read_text()))))
