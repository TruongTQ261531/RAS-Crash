from more import *
kv={'de':'10.1109/jsen.2025.3536806','spectral':'10.1109/tsp.2025.3590466','detect':'10.1109/tit.2026.3659093'}
src={k:'https://api.crossref.org/works/'+v for k,v in kv.items()}
for k,t in {'yang':'Online self-calibration for visual inertial navigation systems models analysis degeneracy','yang2':'Yang multi-IMU calibration observability','chen':'accelerometer array','chen2':'inertial sensor array calibration','chen3':'gyroscope-free','mimu':'OpenShoe MIMU4444','hoff':'The variation of the spectrum of a normal matrix'}.items():
    filter='&filter=from-pub-date:2021-01-01,until-pub-date:2021-12-31,issn:1530-437X&query.author=Chen' if k.startswith('chen') else ('&query.author=Yang&filter=issn:0278-3649' if k.startswith('yang') else '')
    src['cr'+k]='https://api.crossref.org/works?rows=8&query.title='+quote(t)+filter
    src['o'+k]='https://api.openalex.org/works?search='+quote(t)+'&per_page=10'
src['yanglist']='https://api.crossref.org/journals/0278-3649/works?filter=from-pub-date:2024-01-01,until-pub-date:2024-12-31&query.author=Yang&rows=60'
src['mimu2']='https://www.openshoe.org/?page_id=54'
src['arxall']='https://export.arxiv.org/api/query?search_query=ti%3A%22Self-Calibration+of+Inertial+Sensor+Arrays%22'
src['mimuarchive']='https://raw.githubusercontent.com/hcarlsso/Self-Calibration-Inertial-Sensor-Arrays-BCD.jl/2f2a8b179882f05b2343e1be6e861af50d583b3d/experimental_data/calibration/REAME.md'
collect(src,'sources4')
