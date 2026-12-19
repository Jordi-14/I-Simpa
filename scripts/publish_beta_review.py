#!/usr/bin/env python3
"""Assemble observed beta checks and screenshots without promoting release gates."""
import argparse
import base64
from datetime import date
import hashlib
import html
import json
from pathlib import Path
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'build/distributable-beta')
    args=parser.parse_args();out=args.output.resolve()
    def read(name):return json.loads((out/name).read_text())
    corpus=read('compatibility-corpus.json');resources=read('resources-theatre/resources.json')
    final_resources=read('resources-final-small/resources.json');assert final_resources['passed']
    package=read('installer/package.json');browser=read('browser/browser-proof.json');native=read('native-ui/native-host-checks.json')
    assert all(r['passed'] for r in (corpus,resources,package,browser,native))
    frontend_sha=package['bundledFileHashes']['Contents/Resources/frontend/index.html']
    assert native['packageManifest']['sourceCommit']==package['sourceCommit']
    assert native['packageManifest']['frontendSha256']==browser['frontendSha256']==frontend_sha
    def python_tree(commit):return subprocess.check_output(['git','rev-parse',commit+':src/workbench'],cwd=ROOT,text=True).strip()
    assert python_tree(final_resources['sourceCommit'])==python_tree(package['sourceCommit'])
    assert len(corpus['projects'])==10 and all(p['originalUnchanged'] and p['roundtrip']['passed'] for p in corpus['projects'])
    assert len(resources['cycles'])>=3 and all(c['serviceCollected'] for c in resources['cycles'])
    tests=[]
    for name in ['beta-compatibility-tests.log','beta-remaining-tests.log','beta-cleanup-final.log']:
        path=ROOT/'build'/name;log=path.read_text();match=re.search(r'Ran (\d+) tests? in ([\d.]+)s\s+OK\s*$',log)
        assert match,'Test log is incomplete or failed: '+name
        tests.append(dict(log=str(path.relative_to(ROOT)),tests=int(match[1]),elapsedSeconds=float(match[2]),sha256=sha(path)))
    frontend=json.loads((ROOT/'build/workbench-verification.json').read_text())
    assert frontend['passed'] and len(frontend['frontend']['contracts'])==23
    gate=dict(date=str(date.today()),state='locally_verified_beta',milestone='https://github.com/Jordi-14/I-Simpa/milestone/1',pullRequest='https://github.com/Jordi-14/I-Simpa/pull/21',candidate={k:package[k] for k in ('build','sourceCommit','architecture','minimumMacOS','signing')},
        sourcePythonTree=python_tree(package['sourceCommit']),frontendSha256=frontend_sha,
        compatibility=dict(projects=10,roundtrips=10,originalsUnchanged=True,exactGeometryBuffers=True,retainedNonDocumentMembers=sum(p['roundtrip']['exactRetainedMembers'] for p in corpus['projects']),historicalReportMembers=sum(p['historicalReportMembers'] for p in corpus['projects']),scope=corpus['scope']),
        regressions=tests,frontendLogicSuites=23,frontendBuild=True,
        resources=resources,finalSourceTeardown=final_resources,
        installer={k:package[k] for k in ('installer','installerSha256','installerBytes','strictSignatureVerified','shippingQAChannel','auditedNativeObjects','bundledLibsimpaUtility')},
        auditedBundledFiles=len(package['bundledFileHashes']),packageEvidenceSha256=sha(out/'installer/package.json'),
        readOnlyInstalledRuntime=package['readOnlyInstallerRuntime'],
        browser=dict(passed=True,checks=len(browser['checks']),scope=browser.get('scope','Isolated Chromium, synthetic scaling; physical-device acceptance separate.'),theatreOpenMilliseconds=browser['theatreOpenMilliseconds']),
        nativeHost=dict(passed=True,checks=len(native['checks']),scope=native['scope'],viewportLayout=native['detachedViewportLayout']),
        extensionLanes=[dict(lane='Standalone libsimpa utilities',status='locally_verified_smoke',evidence='Bundled interpreter loads native vec3 and checks its length from the read-only mounted installer.'),dict(lane='Versioned application API tools/hooks',status='locally_verified_subset',evidence='Native workspace and ApplicationHooks regressions; imported code remains untrusted until explicitly enabled in each session.'),dict(lane='Legacy GUI-toolkit extensions',status='unavailable_in_modern_host',evidence='Opaque project content is preserved; no automatic wxPython extension execution or toolkit compatibility is claimed.')],
        platforms=[dict(platform='macOS Intel',state='locally_verified',revision=package['sourceCommit']),dict(platform='macOS Apple Silicon',state='not_run_this_revision'),dict(platform='Windows',state='not_run_this_revision'),dict(platform='Linux',state='not_run_this_revision')],
        hostedActionsRuns=0,productionQualified=False,humanAccepted=False,
        pending=['Physical trackpad/mouse and monitor unplug/replug acceptance','Another clean compatible machine and screen-reader/representative-user acceptance','Developer-ID signing and notarization','Selected current-revision cross-platform qualification and remaining full legacy/scientific acceptance'],
        attempts=[{'artifact':'build/beta-installer.log','finding':'Canonical /private/var aliases normalized in the mounted-path audit.'},{'artifact':'build/distributable-beta/native-ui-wk-snapshots/native-host-checks.json','finding':'Visual review exposed a stretched detached toolbar; the portal now retains its column layout and the native test asserts its height/gap. Exact GPU frames are saved separately from WebKit compositor snapshots.'}],
        acceptance='Docs/redesign/acceptance/distributable-beta.md',review=str(out/'review.html'))
    e=html.escape
    body='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>I-Simpa distributable beta</title><style>body{font:16px/1.5 system-ui;color:#20384e;background:#f1f5f8;margin:0}main{max-width:1120px;margin:auto;padding:28px}section,figure{background:white;border:1px solid #d6e0e9;border-radius:10px;padding:24px;margin:20px 0}img{width:100%;height:auto}td,th{text-align:left;padding:9px;border-bottom:1px solid #d6e0e9}table{border-collapse:collapse;width:100%}figcaption{padding-top:12px;color:#526c81}code{overflow-wrap:anywhere}</style><main>'''
    body+=f'<h1>I-Simpa Beta {e(package["build"])}</h1><p>Locally verified Intel macOS beta · source <code>{e(package["sourceCommit"])}</code></p>'
    body+='<section><h2>Feature preservation and delivery</h2><p>All ten legacy projects open and save/reopen with exact readable inputs, geometry buffers and retained raw members. All original hashes remain unchanged. The accepted frontend is preserved.</p><table><tr><th>Observation</th><th>Result</th></tr>'
    for label,value in [('Compatibility regression group',str(tests[0]['tests'])+' passed'),('Additional recovery/readers/CAD regression group',str(tests[1]['tests'])+' passed'),('Frontend', 'Build and 23 logic suites passed'),('Browser walkthrough',str(len(browser['checks']))+' observations passed'),('Native windows',str(len(native['checks']))+' observations passed'),('Final cache isolation',str(tests[2]['tests'])+' passed'),('Installer','Read-only bundled fresh TetGen/SPPS and exact result save/reopen passed'),('GitHub Actions','0 runs')]:
        body+='<tr><td>'+e(label)+'</td><td>'+e(value)+'</td></tr>'
    body+='</table></section><section><h2>Sustained theatre use</h2><p>Each cycle opens the complete study, repeatedly inspects captured results, queries a saved comparison, exports a report, saves/reopens, and closes the service. Original hashes and exact result buffers are checked.</p><table><tr><th>Cycle</th><th>Open, seconds</th><th>RSS after close, MiB</th><th>Service collected</th></tr>'
    for i,c in enumerate(resources['cycles']):
        memory=round(c['rssAfterClose']/1024**2,1) if c['rssAfterClose'] is not None else 'Not measured'
        body+=f'<tr><td>{i+1}</td><td>{c["timingsSeconds"]["open"]:.2f}</td><td>{memory}</td><td>{c["serviceCollected"]}</td></tr>'
    body+='</table><p>RSS is an operational observation, includes allocator retention and excludes the desktop/WebKit processes. Open project sessions and idempotent command receipts remain retained until shutdown.</p></section>'
    for directory,name,caption in [('browser','07-theatre-actual-spl','Captured theatre mapping in the accepted Results workspace.'),('browser','08-theatre-actual-response','Actual point response and guarded acoustic metrics.'),('native-ui','native-detached-frame-front','Actual native-window WebGL frame. It continues to render independently of the main window; WebKit compositor snapshots omit accelerated layers.')]:
        image=out/directory/(name+'.png');data=base64.b64encode(image.read_bytes()).decode()
        body+=f'<figure><img alt="{e(caption)}" src="data:image/png;base64,{data}"><figcaption>{e(caption)}</figcaption></figure>'
    body+='<section><h2>Install and accept</h2><p>Open the installer and drag the complete I-Simpa Beta app to Applications. Quit an older I-Simpa first. Testing.md in the installer contains the short acceptance walkthrough.</p>'
    body+=f'<p>Installer SHA-256: <code>{package["installerSha256"]}</code></p><p>Local ad-hoc signing; this Mac and read-only mounted runtime were tested. Another clean machine, physical devices/screens, accessibility, notarization and current-revision other-platform checks remain open. No stable-release or complete scientific/legacy gate is promoted.</p></section></main></html>'
    review=out/'review.html';review.write_text(body)
    gate['reviewSha256']=sha(review)
    target=ROOT/'Docs/redesign/gates/distributable-beta-20261217.json';target.write_text(json.dumps(gate,indent=2)+'\n')
    (out/'verification.json').write_text(json.dumps(gate,indent=2)+'\n')
    print(review)


if __name__=='__main__':main()
