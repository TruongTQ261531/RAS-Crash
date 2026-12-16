"""Reject any changed range, release, role allocation or encoder before extraction."""
from prepare_v3 import freeze,ranges
from pathlib import Path
import hashlib,json

def check():
    assert json.loads(json.dumps(freeze()))==json.load(open('split.json'))
    receipt=json.load(open('extended_ranges.json'))
    for job,row in zip(ranges(),receipt,strict=True):
        kind,file_id,start,end,offset=job
        assert [file_id,start-offset,end-offset]==row[:3]
        with open('frames.zip' if kind=='image' else 'signals.zip','rb') as source:
            source.seek(start)
            payload=source.read(end-start)
            assert len(payload)==end-start and hashlib.sha256(payload).hexdigest()==row[-1]
    print('Verified original receipt, split and',len(receipt),'extended ranges')

if __name__=='__main__':check()
