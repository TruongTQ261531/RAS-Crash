from more import *
related={'liang':'10.1016/j.jsc.2025.102542','gauge':'10.1109/tim.2026.3738213','tune':'10.1109/icra55743.2025.11127527'}
items={k:'https://api.crossref.org/works/'+v for k,v in related.items()}
items.update({'pengpdf':'https://proceedings.mlr.press/v139/peng21a/peng21a.pdf','mimd':'https://www.openshoe.org/wp-content/uploads/2015/11/MIMU4444_Datasheet.pdf','axapi3':'https://export.arxiv.org/api/query?search_query=id:2403.15494&start=0&max_results=1'})
terms=['IEEE Sensors Journal 25 6 9998 10014 inertial measurement units','IEEE Sensors Journal fault detection isolation inertial sensor array 2025','Yang 2024 IJRR observability calibration inertial','Chen 2021 IEEE sensors journal gyro free inertial accelerometer arrays','shuffled linear regression spectral matching','detection multivariate shuffled low-degree transition','normal matrices variation spectrum Hoffman Wielandt','self-calibration inertial sensor arrays Carlsson arxiv','Osmium MIMU4444 OpenShoe','DE-FDI redundant inertial gyroscope fault']
for i,t in enumerate(terms):
    items['query'+str(i)]='https://api.crossref.org/works?rows=6&query.bibliographic='+quote(t)
    items['alex'+str(i)]='https://api.openalex.org/works?search='+quote(t)+'&per_page=5'
collect(items,'sources3')
