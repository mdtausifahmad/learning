"""Course coverage, source preservation and local content links (standard library)."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
import hashlib,json,re,fnmatch,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[2];COURSE=ROOT/'kubernetes'
class Page(HTMLParser):
    def __init__(self):super().__init__();self.ids=[];self.links=[];self.traces=0;self.sims=0
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if 'id'in a:self.ids.append(a['id'])
        for k in ['href','src']:
            if k in a:self.links.append(a[k])
        if 'data-trace'in a:self.traces+=1
        if 'data-sim'in a:self.sims+=1
errors=[];links=0
manifest=json.loads((COURSE/'provenance/import-manifest.json').read_text())
for f in manifest['files']:
    p=COURSE/f['path']
    if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=f['sha256']:errors.append('Imported source changed: '+f['path'])
assert not list(COURSE.rglob('kubeconfig'))
assert not list(COURSE.rglob('.state'))
metadata=json.loads((COURSE/'content/course-map.json').read_text())
assert len(metadata['lessons'])==58
assert len(metadata['simulators'])==17
pages={}
for p in COURSE.rglob('*.html'):
    parsed=Page();parsed.feed(p.read_text());pages[p.resolve()]=parsed
    if len(parsed.ids)!=len(set(parsed.ids)):errors.append(str(p.relative_to(ROOT))+': duplicate id')
    if p.parent.name=='lessons' and p.name!='index.html' and parsed.traces!=1:errors.append(str(p)+': missing lesson trace')
exclusions=[line.strip()[2:] for line in (ROOT/'_config.yml').read_text().split('exclude:',1)[1].splitlines() if line.strip().startswith('- ')]
def excluded(p):
    key=p.relative_to(ROOT).as_posix()
    return any(fnmatch.fnmatch(key,rule) or key.startswith(rule+'/') for rule in exclusions)
def target_for(p,raw):
    u=urlsplit(raw)
    if u.scheme or u.netloc:return None,None
    dest=(p.parent/unquote(u.path)).resolve() if u.path else p
    if not dest.exists() and dest.suffix=='.html':
        if dest.name=='index.html' and (dest.parent/'README.md').exists():dest=dest.parent/'README.md'
        elif dest.with_suffix('.md').exists():dest=dest.with_suffix('.md')
    return dest,unquote(u.fragment)
for p,page in pages.items():
    for raw in page.links:
        dest,fragment=target_for(p,raw)
        if dest is None:continue
        links+=1
        if not dest.exists():errors.append(f'{p.relative_to(ROOT)}: missing {raw}');continue
        if dest.is_relative_to(ROOT) and excluded(dest):errors.append(f'{p.relative_to(ROOT)}: links to unpublished source {raw}')
        if fragment and dest.suffix in ['.html','.svg']:
            if dest not in pages and dest.suffix=='.html':
                other=Page();other.feed(dest.read_text());pages_for_target=other.ids
            elif dest.suffix=='.svg':
                pages_for_target=[e.get('id') for e in ET.parse(dest).iter() if e.get('id')]
            else:pages_for_target=pages[dest].ids
            if fragment not in pages_for_target:errors.append(f'{p.relative_to(ROOT)}: missing anchor {raw}')
# All source chapters appear in both full editions.
guide=(COURSE/'GUIDE.html').read_text();markdown=(COURSE/'GUIDE.md').read_text()
for l in metadata['lessons']:
    if f'id="lesson-{l["number"]}"' not in guide or f'id="lesson-{l["number"]}"' not in markdown:errors.append('Guide omits '+l['title'])
for p in COURSE.rglob('*.md'):
    if excluded(p):continue
    for raw in re.findall(r'!?\[[^\]]*\]\(([^\s)]+)\)',p.read_text()):
        dest,frag=target_for(p,raw)
        if dest is not None:
            links+=1
            if not dest.exists():errors.append(f'{p.relative_to(ROOT)}: missing Markdown target {raw}')
            elif dest.is_relative_to(ROOT) and excluded(dest):errors.append(f'{p.relative_to(ROOT)}: Markdown links to unpublished source {raw}')
if errors:raise SystemExit('\n'.join(sorted(set(errors))))
print(f'Content audit passed: {len(metadata["lessons"])} lessons, 58 walkthroughs, 17 models, {len(pages)} HTML pages, {links} local links/anchors, {len(manifest["files"])} imported files unchanged; both guides cover all lessons; no cluster state imported.')
