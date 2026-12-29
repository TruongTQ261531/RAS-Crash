from more import *
items={'yang':'10.1177/02783649241245726','yangchen':'10.1109/jsen.2021.3054381','hoff':'10.1215/s0012-7094-53-02004-3'}
src={k:'https://api.crossref.org/works/'+v for k,v in items.items()}
src['arxivbulk']='https://export.arxiv.org/api/query?'+__import__('urllib').parse.urlencode({'id_list':','.join(ids),'max_results':20})
src['arxivapi4']='https://export.arxiv.org/api/query?search_query=all:inertial&max_results=1'
for k,q in enumerate(['gyroscope-free','gyro-free inertial','multi-imu','accelerometers accelerometer inertial','inertial measurements']):
    src['ieee'+str(k)]='https://api.crossref.org/journals/1530-437X/works?query.title='+quote(q)+'&rows=30&filter=from-pub-date:2021-01-01,until-pub-date:2021-12-31'
src['pdfmicro']='https://www.mdpi.com/2072-666X/15/3/346/pdf'
src['microOA']='https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=DOI:10.3390/mi15030346&format=json'
src['arra']='https://www.openshoe.org'
src['arraydoc']='https://www.openshoe.org/wp-content/uploads/2016/02/MIMU4444.pdf'
src['dataArticle']='https://pmc-oa-opendata.s3.amazonaws.com/PMC11450167.1/PMC11450167.1.xml'
src['agency']='https://api.crossref.org/works/10.6084/m9.figshare.26927089.v1/agency'
collect(src,'sources5')
