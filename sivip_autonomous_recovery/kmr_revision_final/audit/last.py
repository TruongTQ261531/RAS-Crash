from more import *
s={'microFull':'https://www.ebi.ac.uk/europepmc/webservices/rest/PMC10972093/fullTextXML','microFull2':'https://pmc-oa-opendata.s3.amazonaws.com/PMC10972093.1/PMC10972093.1.xml','springerpolicy':'https://www.springernature.com/gp/editorial-policies/artificial-intelligence--ai-/25428500','journ':'https://www.springer.com/journal/11760/submission-guidelines'}
for k in ('hoff','yang','yangchen','smimu','carl','de','distill','nie','micro','toepl','pan','slaw','koka','peng','schopp','unc','chang','lu','beckreg'):
    d=json.load(open('audit/cache/'+k))['message']
    s['landing'+k]=d['resource']['primary']['URL']
    if k in ['hoff','yang','micro','de','chen','yangchen','carl','koka','toepl','peng','slaw']:
        s['info'+k]='https://api.openalex.org/works/https://doi.org/'+d['DOI']
collect(s,'sources6')
