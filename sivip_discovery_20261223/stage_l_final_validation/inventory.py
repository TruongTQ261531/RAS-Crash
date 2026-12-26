"""Check historical archives, receipts and Python import closure from the pinned repository."""
import ast, hashlib, json, zipfile, csv, sys
from pathlib import Path
from audit import L,D,K,G,J

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def inventory():
    z=K/'artifact_v1_2/kmrds_stage_k_artifact.zip'
    with zipfile.ZipFile(z) as a:
        assert a.testzip() is None and len(a.namelist())==65
        archived={Path(n).name for n in a.namelist()}
    assert sha(z)=='34e937bc1dc3370e7928d430929e706005d93944281b5a4f79d6a801f7a4230b'
    for p in [K/'SHA256SUMS.txt',K/'SHA256SUMS_V2_RFU_FIX.txt',D/'stage_f/PROTOCOL_SHA256.txt']:
        for l in p.read_text().splitlines():
            h,n=l.split()
            assert sha(D.parent/n)==h
    # Resolve local modules recursively, including function-local imports.
    modules={p.stem:p for folder in (D/'kmrds',K,K/'candidate_kmrds',G,J) for p in folder.glob('*.py')}
    queue=list(K.glob('*.py'))+[G/'run_studies_2_to_5.py',J/'run_phase5_bounded_confirmation.py',modules['test_kmrds'],modules['test_candidate']]
    seen=set()
    with (L/'DEPENDENCIES.csv').open('w') as dst:
        w=csv.writer(dst,lineterminator='\n')
        w.writerow(['relative_to_discovery','sha256','basename_in_K_zip','imports','external_packages'])
        while queue:
            p=queue.pop()
            if p in seen: continue
            seen.add(p)
            deps=set()
            for node in ast.walk(ast.parse(p.read_text())):
                if isinstance(node,ast.ImportFrom): deps.add(node.module)
                elif isinstance(node,ast.Import): deps.update(a.name for a in node.names)
            ext={x.split('.')[0] for x in deps if x.split('.')[0] not in sys.stdlib_module_names}
            libs=ext & {'numpy','pandas','scipy','matplotlib'}
            local=sorted({modules[x.split('.')[-1]] for x in deps if x.split('.')[0] in ext-libs})
            queue.extend(local)
            w.writerow([p.relative_to(D),sha(p),p.name in archived,' '.join(str(x.relative_to(D)) for x in local),' '.join(sorted(libs))])
    objects=[]
    def add(stage,ds,o,n,kind):
        url=o.get('url') or 'https://boreas.s3.amazonaws.com/'+o['sequence']+'/'+o['file']
        objects.append([stage,ds,url,n,kind,o['sha256'],'CC BY-NC-SA 3.0' if ds=='KITTI' else 'CC BY 4.0'])
    for stage,folder in [('Dev',D/'stage_c_d'),('Cal',D/'stage_f'),('G',G),('J',J),('K',K)]:
        for f in sorted(folder.glob('*download_receipt.json')):
            d=json.loads(f.read_text())
            if 'objects' in d:
                assert sum(o['bytes'] for o in d['objects'])==d['total_bytes']
                for o in d['objects']: add(stage,'Boreas-RT',o,o['bytes'],'object')
            elif 'kitti_oxts' in d:
                for o in d['boreas2021']: add(stage,'Boreas-2021',o,o['bytes'],'object')
                saving=0
                for o in d['kitti_oxts']:
                    saving+=o['http_range_bytes_fetched']-o['csv_bytes']
                    add(stage,'KITTI',o,o['http_range_bytes_fetched'],'ranges, hash of derived OXTS CSV')
            else:
                o=d['priority_a_navinst']
                assert o['range'][1]-o['range'][0]+1==o['bytes']
                add(stage,'NavINST Urban02 Day',o,o['bytes'],'inclusive 82494061-247476283')
    total=sum(o[3] for o in objects)
    assert total-saving==1924628623 and len(set(o[2] for o in objects))==len(objects)
    with (L/'DATA_INPUTS.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['stage','dataset','url','payload_bytes','hash_scope','receipt_sha256','license_as_recorded'])
        w.writerows(objects)
    docs=sum(x[3] for x in map(json.loads,(L/'SOURCE_CHECKS.jsonl').read_text().splitlines()) if x[2]==200)
    info=dict(K_zip_sha256=sha(z),K_zip_entries=65,K_crc='PASS',recorded_cache=total-saving,
              range_minus_csv=saving,receipt_payload_total=total,remaining_payload_ceiling=2000000000-total,
              raw_files_present=False,new_sensor_bytes=0,successful_document_bytes=docs,
              historical_index_range=142800,remaining_if_documentation_and_index_counted_before_unmetered_metadata=2000000000-total-docs-142800)
    (L/'BUDGET.json').write_text(json.dumps(info,indent=2)+'\n')
if __name__=='__main__':
    inventory()
