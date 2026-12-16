"""Reference checks for development evaluation; no model fitting or dataset access.
Synthetic self-tests verify mechanics only, not scientific performance.
"""
import argparse
import csv
import json
import math
import random
from collections import defaultdict


def operating_point(labels, scores, threshold):
    if len(labels) != len(scores) or not labels:
        raise ValueError('nonempty aligned labels and scores required')
    if set(labels) != {0, 1} or not math.isfinite(threshold):
        raise ValueError('both binary classes and finite threshold required')
    if any(not math.isfinite(s) or not 0 <= s <= 1 for s in scores):
        raise ValueError('scores must be finite probabilities')
    tp = sum(y == 1 and s >= threshold for y, s in zip(labels, scores))
    fp = sum(y == 0 and s >= threshold for y, s in zip(labels, scores))
    pos = sum(labels)
    neg = len(labels) - pos
    return dict(tp=tp, fp=fp, fn=pos-tp, tn=neg-fp, recall=tp/pos, fpr=fp/neg)


def fixed_validation_threshold(labels, scores, recall=0.90):
    operating_point(labels, scores, 0.5)
    if not 0 < recall <= 1:
        raise ValueError('invalid recall target')
    positives = sorted((s for y, s in zip(labels, scores) if y == 1), reverse=True)
    return positives[math.ceil(recall*len(positives))-1]


def compare(sensor, candidate):
    if sensor['tp']+sensor['fn'] != candidate['tp']+candidate['fn'] or sensor['fp']+sensor['tn'] != candidate['fp']+candidate['tn']:
        raise ValueError('comparators must share denominators; caller must verify identical event IDs')
    reduction = None if sensor['fp']==0 else 1-candidate['fp']/sensor['fp']
    return dict(relative_fpr_reduction=reduction, recall_delta=candidate['recall']-sensor['recall'],
                recall_floor_met=candidate['recall']>=0.90,
                no_recall_loss=candidate['recall']>=sensor['recall'],
                point_fpr_target_met=reduction is not None and candidate['fp']*10<=sensor['fp']*9)


def validate_manifest(rows):
    """Rows: event_id, split (train/validation/test), exposed (0/1), group_id optional.
    Group IDs are caller-supplied; this does NOT certify their provenance.
    """
    seen = set()
    groups = defaultdict(set)
    missing = 0
    for row in rows:
        event, split, exposed = row['event_id'], row['split'], row['exposed']
        group = row.get('group_id', '')
        if not event or event in seen or split not in {'train','validation','test'} or exposed not in {'0','1'}:
            raise ValueError('invalid or duplicate manifest row')
        seen.add(event)
        if split == 'test' and exposed == '1':
            raise ValueError('previously exposed event in final test')
        if group:
            groups[group].add(split)
        else:
            missing += 1
    if not seen:
        raise ValueError('empty manifest')
    if any(len(splits)>1 for splits in groups.values()):
        raise ValueError('provided group crosses partitions')
    return dict(events=len(seen), missing_group_ids=missing, independence_verified=False)


def within_stratum_derangement(ids, strata, seed):
    """Offline negative control only; never use true labels at inference.
    Singleton strata are excluded, not silently counted as shuffled.
    """
    if len(ids)!=len(strata) or len(set(ids))!=len(ids):
        raise ValueError('unique aligned IDs required')
    groups=defaultdict(list)
    for event, stratum in zip(ids,strata):
        groups[stratum].append(event)
    rng=random.Random(seed)
    pairs={}
    for group in groups.values():
        if len(group)<2:
            continue
        group=sorted(group)
        rng.shuffle(group)
        pairs.update(zip(group, group[1:]+group[:1]))
    return pairs


def pilot_summary(r):
    a=r['pooled']['sensor']; b=r['pooled']['late']; c=r['pooled']['selective']
    n=r['audit']['usable']['Near-Crash']; p=r['audit']['usable']['Crash']
    if any(not (0<=x['TP']<=p and 0<=x['FP']<=n) for x in (a,b,c)):
        raise ValueError('inconsistent counts')
    fixed_corrections=r['utility']['late_vs_sensor']['corrected']
    return dict(crashes=p, near_crashes=n, sensor_fp=a['FP'], target_max_fp=a['FP']*9//10,
                fixed_decision_oracle_min_fp=max(0,a['FP']-fixed_corrections),
                late_ap_delta=b['AP']-a['AP'], late_fp_delta=b['FP']-a['FP'],
                selective_fp_delta=c['FP']-a['FP'], modeled_call_reduction=1-c['invoked']/(n+p),
                actual_latency_savings_verified=False, scientific_acceptance='FAIL',
                generalization_acceptance='NOT_EVALUATED', engineering_acceptance='NOT_EVALUATED')


def self_test():
    y=[1,1,0,0]; s=[.9,.7,.8,.1]
    assert fixed_validation_threshold(y,s)==.7
    a=operating_point(y,s,.7); b=operating_point(y,[.9,.7,.2,.1],.7)
    assert a['fp']==1 and b['fp']==0 and compare(a,b)['point_fpr_target_met']
    assert compare(b,b)['relative_fpr_reduction'] is None
    assert not compare(b,b)['point_fpr_target_met']
    rows=[dict(event_id='x',split='train',exposed='1',group_id='g'),dict(event_id='y',split='test',exposed='0',group_id='h')]
    assert not validate_manifest(rows)['independence_verified']
    for bad in [[rows[0],dict(rows[1],exposed='1')],[rows[0],dict(rows[1],group_id='g')],[rows[0],rows[0]]]:
        try: validate_manifest(bad)
        except ValueError: pass
        else: raise AssertionError('invalid manifest accepted')
    m=within_stratum_derangement(['a','b','c','d','e'],[0,0,1,1,2],9)
    assert m=={'a':'b','b':'a','c':'d','d':'c'} and 'e' not in m
    assert m==within_stratum_derangement(['a','b','c','d','e'],[0,0,1,1,2],9)
    try: operating_point(y,[.9,float('nan'),.2,.1],.7)
    except ValueError: pass
    else: raise AssertionError('nan accepted')
    print('PASS: 10 reference assertions/check groups; synthetic fixtures only')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--self-test',action='store_true')
    parser.add_argument('--pilot')
    parser.add_argument('--manifest')
    args=parser.parse_args()
    if args.self_test: self_test()
    if args.pilot:
        with open(args.pilot) as f: print(json.dumps(pilot_summary(json.load(f)),indent=2))
    if args.manifest:
        with open(args.manifest,newline='') as f: print(json.dumps(validate_manifest(list(csv.DictReader(f))),indent=2))
