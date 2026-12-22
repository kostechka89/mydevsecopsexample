import base64
import json
import os
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

host = os.environ['SONAR_HOST_URL'].rstrip('/')
token = os.environ['SONAR_TOKEN']
key = next(line.split('=', 1)[1].strip() for line in
           Path('sonar-project.properties').read_text().splitlines()
           if line.startswith('sonar.projectKey='))
auth = base64.b64encode((token + ':').encode()).decode()


def api(path, **params):
    request = Request(host + '/api/' + path + '?' + urlencode(params),
                      headers={'Authorization': 'Basic ' + auth})
    with urlopen(request, timeout=30) as response:
        return json.load(response)


issues = []
page = 1
while True:
    result = api('issues/search', componentKeys=key, resolved='false', ps=500, p=page)
    issues.extend(result['issues'])
    if len(issues) >= result['paging']['total']:
        break
    page += 1
hotspots = []
page = 1
while True:
    result = api('hotspots/search', project=key, ps=500, p=page)
    hotspots.extend(result['hotspots'])
    if len(hotspots) >= result['paging']['total']:
        break
    page += 1
gate = api('qualitygates/project_status', projectKey=key)['projectStatus']
measures = api('measures/component', component=key,
               metricKeys='vulnerabilities,bugs,code_smells,security_hotspots')['component']['measures']
report = dict(project=key, commit=os.getenv('CI_COMMIT_SHA'),
              pipeline=os.getenv('CI_PIPELINE_URL'), issues=issues,
              hotspots=hotspots, quality_gate=gate, measures=measures)
Path('sast-results.json').write_text(json.dumps(report, ensure_ascii=False, indent=2))
print('Project:', key)
print('Commit:', os.getenv('CI_COMMIT_SHA', 'local'))
print('Quality Gate:', gate['status'])
for measure in measures:
    print(measure['metric'] + ':', measure['value'])
for issue in issues:
    print(f"{issue.get('type')} | {issue['component']}:{issue.get('line', '?')} | "
          f"{issue['rule']} | {issue['message']}")
for hotspot in hotspots:
    print(f"SECURITY_HOTSPOT | {hotspot['component']}:{hotspot.get('line', '?')} | "
          f"{hotspot['ruleKey']} | {hotspot['message']}")
print('Security hotspots require manual review; they are not confirmed vulnerabilities.')
