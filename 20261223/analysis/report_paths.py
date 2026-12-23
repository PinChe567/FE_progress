"""Fixed report cohort and locations. Resolve individual tests, never rely on test number alone."""
from pathlib import Path
import json
HERE=Path(__file__).resolve().parent
DATA=HERE.parents[1]/'data'
FINAL=DATA/'final data'
ALL_SUBJECTS=json.loads((HERE/'subjects.json').read_text(encoding='utf8'))
CONTROLS={k:v for k,v in ALL_SUBJECTS.items() if v['condition'].startswith('blank_')}
COHORT={k:v for k,v in ALL_SUBJECTS.items() if k not in CONTROLS}
BARS={'light','dark','random'}
BY_TEST={(r['date'],r['folder']):r for r in ALL_SUBJECTS.values()}

def locate(relative):
    locations=[q for root in (FINAL,DATA) if (q:=root/relative).is_dir()]
    if len(locations)!=1:
        raise FileNotFoundError(f"Expected one copy of {relative}, got {locations}")
    return locations[0]

def subject(key):
    v=ALL_SUBJECTS[key]
    return locate(Path(v['directory'])/v['date']/v['folder'])

def bar_folder(day,test):
    return locate(Path(BY_TEST[day,'one_d_test_'+test]['directory'])/day/('one_d_test_'+test))

def roster():
    return [(k,r['date'],r['test'],r['condition']) for k,r in COHORT.items() if r['condition']!='sweep']

def _in_cohort(value):
    """Match session identifiers against subjects.json while passing through metadata."""
    if isinstance(value, str) and len(value)==3 and 'A' <= value[0] <= 'Z' and value[1:].isdigit():
        return value in COHORT
    return True

def filter_records(data):
    """Select the current cohort in both sample-keyed maps and lists of trial records."""
    if isinstance(data, dict):
        return {k:filter_records(v) for k,v in data.items() if _in_cohort(k)}
    if isinstance(data, list):
        return [filter_records(v) for v in data
                if not isinstance(v, dict) or _in_cohort(v.get('sample'))]
    return data

class SessionTree:
    """The 12/09 notebook readers look up root / day / folder."""
    def __init__(self,day=None):self.day=day
    def __truediv__(self,key):
        if self.day is None:return SessionTree(str(key))
        row=BY_TEST[str(self.day),str(key)]
        return locate(Path(row['directory'])/row['date']/row['folder'])

class Notebook:
    def __init__(self,path):
        self.path=path
        self.parent=SessionTree()
    def read_text(self,*args,**kwargs):return self.path.read_text(*args,**kwargs)
    def read_bytes(self):return self.path.read_bytes()
    def __str__(self):return str(self.path)

class LegacyBase:
    def __truediv__(self,name):
        if str(name).replace('\\','/') in ('data/one dimensional experiment','data/light grid'):return SessionTree()
        return DATA.parent/name

class LegacyReport:
    parent=LegacyBase()
    def __truediv__(self,key):return HERE.parent/key

def archive(key):
    if key not in ('C03','D02','G02'):return None
    folder=subject(key)
    if any(folder.glob('*_trial_??.csv')):return None
    saved=json.loads((folder/'analysis_records.json').read_text('utf8'))
    assert saved['sample']==key and saved['date']==COHORT[key]['date']
    return saved

def seed_preserved(cache):
    import shutil
    cache.mkdir(exist_ok=True)
    for key in ('C03','D02','G02'):
        if not archive(key):continue
        for file in subject(key).glob(key+'_*'):
            if file.suffix in ('.npz','.json'):
                shutil.copy2(file,cache/file.name)
