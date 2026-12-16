"""Freeze the index split first. Only acquire the registered development blocks."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

import fetch
from recovery_checks import validate_manifest

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def layout():
    with zipfile.ZipFile("frames.zip") as images, zipfile.ZipFile("signals.zip") as sensors:
        previous = fetch.selection(images, sensors)
        ends = [i for i in images.infolist() if i.filename.endswith('/End.jpg')]
        traces = {Path(i.filename).stem: i for i in sensors.infolist() if i.filename.endswith('.json')}
        rows, selected = [], {}
        for block in range(8):
            first, end = block * len(ends)//8, (block+1) * len(ends)//8
            for pos, info in enumerate(ends[first:end]):
                event = info.filename.split('/')[1]
                role = 'train' if pos < 572 else ('validation' if pos < 694 else 'test')
                rows.append(dict(event_id=event, split=role, exposed=str(int(event in previous)),
                                 group_id=f'{block}-{role}'))
                if pos < 96:
                    selected[event] = (block, pos, info, traces.get(event))
        assert set(previous) == {e for e, x in selected.items() if x[1] < 32}
        assert len(selected) == 768
        return rows, selected


def freeze():
    receipt = json.loads(Path('receipt.json').read_text())
    for name, checksum in receipt['complete_or_index_sha256'].items():
        assert fetch.sha256(Path(name)) == checksum
    assert fetch.sha256(Path('visual.onnx')) == receipt['model_sha256']
    for chunk in receipt['ranges']:
        sensor = chunk['id'] == 5792
        offset = 0 if sensor else (chunk['id']-5785)*10**9
        with open('signals.zip' if sensor else 'frames.zip','rb') as source:
            source.seek(offset+chunk['start'])
            assert hashlib.sha256(source.read(chunk['stop_exclusive']-chunk['start'])).hexdigest() == chunk['sha256']
    rows, selected = layout()
    assert all(r['split']=='train' for r in rows if r['exposed']=='1')
    record = dict(validate_manifest(rows), roles=dict(Counter(r['split'] for r in rows)),
                  membership_sha256=digest(rows), original_receipt_sha256=fetch.sha256(Path('receipt.json')),
                  exposed_sha256=digest(sorted(r['event_id'] for r in rows if r['exposed']=='1')),
                  development={size: digest(sorted(e for e,x in selected.items() if x[1] < size//8))
                               for size in (256, 512, 768)})
    Path('private_manifest.json').write_text(json.dumps(rows))
    return record


def ranges():
    _, selected = layout()
    with zipfile.ZipFile('frames.zip') as frames, zipfile.ZipFile('signals.zip') as signals:
        allowed = set(selected)
        for b in range(8):
            entries = [x for x in selected.values() if x[0]==b]
            for kind, archive, index in [('image',frames,2),('sensor',signals,3)]:
                start = entries[31][2].header_offset if index==2 else entries[32][3].header_offset
                if index==2:
                    start += 30+len(entries[31][2].filename)+entries[31][2].compress_size
                    last = frames.getinfo(entries[-1][2].filename.replace('End.jpg','Start.jpg'))
                else:
                    last = entries[-1][3]
                stop = last.header_offset+30+len(last.filename)+last.compress_size
                assert 0 < stop-start < (100_000_000 if index==2 else 1_000_000)
                for item in archive.infolist():
                    if start <= item.header_offset < stop and not item.is_dir():
                        member = item.filename.split('/')[1].split('.')[0]
                        if member.isdigit() and member not in allowed:
                            raise ValueError('Range outside development')
                while start<stop:
                    offset = start//10**9*10**9
                    end = min(start+8_000_000,offset+10**9,stop)
                    yield kind, (5785+offset//10**9 if index==2 else 5792), start,end,offset
                    start=end


def acquire():
    jobs = list(ranges())
    with ThreadPoolExecutor(4) as pool:
        paths = list(pool.map(fetch.fetch_span,jobs))
    receipt = []
    for path,(kind, file_id, start, stop, offset) in zip(paths,jobs):
        assert path.stat().st_size == stop-start
        receipt.append([file_id,start-offset,stop-offset,fetch.sha256(path)])
        with open('frames.zip' if kind=='image' else 'signals.zip','r+b') as out:
            out.seek(start)
            out.write(path.read_bytes())
    Path('extended_ranges.json').write_text(json.dumps(receipt,indent=2)+'\n')


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--acquire',action='store_true')
    args=parser.parse_args()
    result=json.dumps(freeze(),indent=2)+'\n'
    split=Path('split.json')
    if split.exists() and split.read_text()!=result:
        raise ValueError('Split drift')
    split.write_text(result)
    print(result,flush=True)
    if args.acquire:
        acquire()
