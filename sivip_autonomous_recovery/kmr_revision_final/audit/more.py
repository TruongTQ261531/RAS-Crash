from fetchmeta import *
def search(k,term):
    return (k,'https://api.crossref.org/works?query.title='+quote(term)+'&rows=3')
queries={'peng':'10.1109/LSP.2020.3019693','toepl':'10.1109/ICASSP55912.2026.11462693','cross':'10.1109/ICASSP49660.2025.10888212','beckreg':'10.1137/060656784','naa':'10.1109/JSEN.2021.3107470','hw':'10.1215/S0012-7094-53-02018-0'}
more={'q_de':'DE-FDI','q_tune':'Tunable Virtual IMU Frame by Weighted Averaging of Multiple Non-Collocated IMUs','q_liang':'A Field-Theoretic View of Unlabeled Sensing','q_yang':'Multi visual inertial system online self calibration Yang','q_chen21':'gyroscope-free inertial measurement unit accelerometer array Chen','q_spectral':'Shuffled Linear Regression via Spectral Matching','q_bound':'A Computational Transition for Detecting Multivariate Shuffled Linear Regression','q_gauge':'Gauge Freedom Optimization for Truncation Error Reduction in Inertial Navigation','q_beld':'Matrix Beck Eldar'}
extra={'pmlr':'https://proceedings.mlr.press/v139/','upcapdf':'https://www.jmlr.org/papers/volume25/22-0816/22-0816.pdf','arxiv2':'https://export.arxiv.org/api/query?id_list=2510.08161','opshoe':'https://openshoe.org/','magmain':'https://raw.githubusercontent.com/ansfl/MAGF-ID/main/README.md','magmaster':'https://raw.githubusercontent.com/ansfl/MAGF-ID/master/README.md','sens':'https://www.mdpi.com/2072-666X/15/3/346','spr2':'https://link.springer.com/journal/11760/submission-guidelines','mrepo':'https://raw.githubusercontent.com/hcarlsso/Self-Calibration-Inertial-Sensor-Arrays-BCD.jl/2f2a8b179882f05b2343e1be6e861af50d583b3d/README.md','mlicense':'https://api.github.com/repos/hcarlsso/Self-Calibration-Inertial-Sensor-Arrays-BCD.jl/license','mimu4444':'https://www.openshoe.org/?page_id=1107','iot':'https://www.openshoe.org/wp-content/uploads/2016/02/MIMU4444_Datasheet.pdf'}
def collect(sources,file):
    with ThreadPoolExecutor(3) as pool:log=list(pool.map(get,sources.items()))
    Path('audit/'+file+'.json').write_text(json.dumps(log,indent=1))
    print([r[0] for r in log if len(r)<4])
if __name__=='__main__':
    collect({**{k:'https://api.crossref.org/works/'+v for k,v in queries.items()},**dict(search(k,v) for k,v in more.items()),**extra},'sources2')
