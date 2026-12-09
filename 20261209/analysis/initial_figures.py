"""Pre-render the reading plates. Only the assay tabs and stimulus hover run at read time."""
import hashlib
import json
import re


SOURCE = ('figure-keys', 'heat-colors', 'bar-angle-data', 'cohort-bar-heat-data',
          'grid-data', 'bar-poster-data', 'session-speed-data', 'cohort-bars-data', 'cohort-grid-data',
          'cohort-speed-data', 'fixation-learning-data', 'notebook-grid-data', 'notebook-one-data',
          'notebook-plots', 'notebook-grid-plots', 'notebook-one-plots', 'assay-readouts',
          'report-heatmaps', 'assay-figures', 'reading-figures', 'reading-comparisons', 'reading-time', 'reading-light', 'reading-assays')
SNAPSHOT = re.compile(r'<!--readplate ([\w-]+) ([a-f0-9]{64})-->(.*?)<!--endreadplate-->', re.S)


def compile_plates(report, audit, jobs):
    data = json.dumps(audit, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    scripts = [(report / 'assets' / (name + '.js')).read_text(encoding='utf-8-sig') for name in SOURCE]
    digest = hashlib.sha256('\0'.join([data, json.dumps(jobs), *scripts]).encode('utf8')).hexdigest()
    cache = report / 'index.html'
    plates = {}
    if cache.is_file():
        plates = {k: markup for k, sha, markup in SNAPSHOT.findall(cache.read_text(encoding='utf8')) if sha == digest}
    missing = [(key, args) for key, args in jobs.items() if key not in plates]
    if missing:
        from playwright.sync_api import Error, sync_playwright
        with sync_playwright() as pw:
            try:
                browser = pw.chromium.launch(channel='chrome',args=['--disable-gpu','--disable-crashpad-for-testing'])
            except Error:
                browser = pw.chromium.launch()
            try:
                page = browser.new_page()
                page.set_content('<script type="application/json" id="population-cohort">' + data.replace('<', r'\u003c') + '</script>')
                for script in scripts:
                    page.add_script_tag(content=script)
                for key, args in missing:
                    plates[key] = page.evaluate('(a)=>window.compileReadingPlate(...a)', args)
            finally:
                browser.close()
    return {k:f'<!--readplate {k} {digest}-->{v}<!--endreadplate-->' for k,v in plates.items()}