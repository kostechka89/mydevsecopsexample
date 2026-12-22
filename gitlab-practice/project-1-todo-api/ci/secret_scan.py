"""Proveryayu kod i istoriyu, otpravlyayu otchet, potom blokiruyu deploy."""
import datetime
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
import uuid


def dojo(path, data=None, multipart=False):
    headers = {'Authorization': 'Token ' + os.environ['DEFECTDOJO_TOKEN']}
    if multipart:
        boundary = 'lab5-' + uuid.uuid4().hex
        body = bytearray()
        for key, value in data.items():
            body.extend(f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"'.encode())
            if key == 'file':
                body.extend(b'; filename="kingfisher.json"\r\nContent-Type: application/json\r\n\r\n')
                body.extend(Path(value).read_bytes())
            else:
                body.extend(b'\r\n\r\n' + str(value).encode())
            body.extend(b'\r\n')
        body.extend(f'--{boundary}--\r\n'.encode())
        headers['Content-Type'] = 'multipart/form-data; boundary=' + boundary
        data = bytes(body)
    req = urllib.request.Request(os.environ['DEFECTDOJO_URL'].rstrip('/') + '/api/v2/' + path,
                                 data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=180) as response:
        return json.load(response)


def main():
    subprocess.run(['git', 'config', '--global', '--add', 'safe.directory', os.getcwd()], check=True)
    if subprocess.check_output(['git', 'rev-parse', '--is-shallow-repository'], text=True).strip() != 'false':
        raise RuntimeError('Istoriya ne polnaya')
    # Otchet pishetsya v /tmp, chtoby skaner ne proveryal svoi rezultat.
    with tempfile.TemporaryDirectory() as tmp:
        report = Path(tmp) / 'kingfisher.json'
        cmd = ['kingfisher', 'scan', '.', '--branch', 'HEAD', '--git-history', 'full', '--rules-path', 'ci/lab-rules.yml',
               '--no-validate', '--no-update-check', '--redact', '--format', 'json', '--output', str(report), '--jobs', '2']
        with open('kingfisher.log', 'w') as log:
            result = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT)
        if result.returncode not in (0, 200, 205):
            raise RuntimeError(f'Oshibka Kingfisher: {result.returncode}')
        parsed = json.loads(report.read_text())
        if not isinstance(parsed.get('findings'), list):
            raise RuntimeError('Net spiska findings')
        audit = parsed.get('audit', {}).get('summary', {})
        if audit.get('scan_partial', 0) or audit.get('scan_failed', 0):
            raise RuntimeError('Skan ne polnyi, zakryvat nahodki nelzya')
        if not parsed.get('audit'):
            raise RuntimeError('Net audita pokrytiya')
        repositories = parsed['audit'].get('repositories', [])
        if len(repositories) != 1 or repositories[0].get('git', {}).get('shallow') is not False:
            raise RuntimeError('Net podtverzhdeniya polnoi istorii Git')
        if repositories[0]['git'].get('tip_sha') != os.environ['CI_COMMIT_SHA']:
            raise RuntimeError('Skaniruetsya drugoi commit')
        Path('kingfisher.json').write_bytes(report.read_bytes())
    engagement = os.environ['DEFECTDOJO_ENGAGEMENT_ID']
    title = 'Kingfisher lab5'
    tests = dojo('tests/?' + urllib.parse.urlencode({'engagement': engagement, 'title': title, 'limit': 100}))['results']
    tests = [test for test in tests if test['title'] == title]
    if len(tests) > 1:
        raise RuntimeError('Naydeno neskolko Test s odnim imenem')
    fields = dict(file='kingfisher.json', scan_type='Kingfisher Scan', active='true', verified='false',
                  minimum_severity='Info', close_old_findings='true', close_old_findings_product_scope='false',
                  scan_date=datetime.date.today().isoformat(), build_id=os.environ['CI_PIPELINE_ID'],
                  commit_hash=os.environ['CI_COMMIT_SHA'], branch_tag=os.environ['CI_COMMIT_REF_NAME'])
    if tests:
        fields['test'] = tests[0]['id']
        endpoint = 'reimport-scan/'
    else:
        fields.update(engagement=engagement, test_title=title)
        endpoint = 'import-scan/'
    response = dojo(endpoint, fields, multipart=True)
    Path('dojo-import.json').write_text(json.dumps(response, indent=2))
    count = len(parsed['findings'])
    Path('secret-summary.json').write_text(json.dumps(dict(findings=count, scanner_exit=result.returncode,
        endpoint=endpoint, commit=os.environ['CI_COMMIT_SHA'], pipeline=os.environ['CI_PIPELINE_ID'], audit=audit), indent=2))
    print(f'Nahodok: {count}; otchet otpravlen cherez {endpoint}')
    return 1 if count else 0


if __name__ == '__main__':
    sys.exit(main())
