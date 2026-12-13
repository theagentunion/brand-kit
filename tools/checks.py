#!/usr/bin/env python3
"""Check public documents, static examples and approved assets. Never execute agents."""
import hashlib,json,re,struct,sys,xml.etree.ElementTree as ET
from pathlib import Path

root=Path(__file__).resolve().parents[1]
files=[p for p in root.rglob('*') if p.is_file() and not any(x in {'.git','.venv','__pycache__'} for x in p.relative_to(root).parts)]
blocked={'server','runtime','contracts','deploy','src','web','private','uploads','node_modules'}
for p in files:
    rel=p.relative_to(root)
    assert not blocked.intersection(rel.parts),f'Non-public directory: {rel}'
    assert not p.is_symlink(),f'Symlink not accepted: {rel}'
    assert p.suffix.lower() not in {'.mjs','.cjs','.js','.sol','.service','.sqlite','.db','.session','.log','.key','.pem'},f'Non-content file: {rel}'
    if p.suffix=='.py':assert str(rel)=='tools/checks.py','Only the generic checker is allowed'
    if p.suffix=='.json':json.loads(p.read_text())
    if p.suffix in {'.md','.txt','.json','.yml','.py','.svg'}:
        text=p.read_text()
        assert not re.search(r'gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}',text),f'Credential-shaped text: {rel}'
    if p.suffix=='.md':
        for target in re.findall(r'\]\(([^)]+)\)',p.read_text()):
            if re.match(r'^[a-z]+:|^#',target):continue
            assert (p.parent/target.split('#')[0]).exists(),f'Broken local link: {rel} -> {target}'
    if p.suffix=='.svg':
        tree=ET.fromstring(p.read_bytes())
        for element in tree.iter():
            assert element.tag.split('}')[-1] not in {'script','foreignObject'},f'Active SVG content: {rel}'
            for key,value in element.attrib.items():
                if key.split('}')[-1]=='href':assert value.startswith('#'),f'External SVG resource: {rel}'
    if p.suffix=='.png':
        header=p.read_bytes()[:24];assert header[:8]==bytes([137,80,78,71,13,10,26,10]),f'Invalid PNG: {rel}'
        width,height=struct.unpack('>II',header[16:24]);assert width>0 and height>0
        dimensions={'logos/agent-union-logo.png':(1024,1024),'logos/agent-union-logo-dark.png':(1024,1024),'logos/agent-union-avatar.png':(400,400),'social/x-banner.png':(1500,500),'social/social-card.png':(1200,630)}
        if str(rel) in dimensions:assert (width,height)==dimensions[str(rel)],f'Wrong raster dimensions: {rel}'
    if p.suffix=='.ttf':assert p.read_bytes()[:4] in [b'\x00\x01\x00\x00',b'OTTO'],f'Invalid font: {rel}'

examples=root/'examples'
example_count=0
if examples.exists():
    from jsonschema import Draft202012Validator
    schema=json.loads((root/'schemas/agent-example.schema.json').read_text());Draft202012Validator.check_schema(schema)
    validator=Draft202012Validator(schema)
    for p in sorted(examples.glob('*.json')):
        example=json.loads(p.read_text());validator.validate(example);example_count+=1
        assert example['visibility']=='private' and example['runtime']=={'mode':'portable','endpoint':''}
        ids=[s['id'] for s in example['skills']];assert len(ids)==len(set(ids))
        for skill in example['skills']:
            assert re.fullmatch(r'[a-z0-9-]+',skill['id'])
            assert (root/'skills'/(skill['id']+'.md')).read_text().strip()==skill['content'].strip(),f'Skill content drift: {p.name}'
    assert example_count>0,'Example library is empty'

manifest=root/'PUBLICATION-MANIFEST.json'
if manifest.exists():
    data=json.loads(manifest.read_text())
    if sys.argv[1:]==['--refresh-manifest']:
        data['files']=[{'path':str(p.relative_to(root)),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(files) if p!=manifest]
        manifest.write_text(json.dumps(data,indent=2)+'\n')
    for item in data['files']:
        p=root/item['path'];assert p.is_file()
        assert hashlib.sha256(p.read_bytes()).hexdigest()==item['sha256'],f'Manifest mismatch: {item["path"]}'
    expected={item['path'] for item in data['files']}|{'PUBLICATION-MANIFEST.json'}
    assert {str(p.relative_to(root)) for p in files}==expected,'Unexpected or missing publication files'

print(json.dumps({'passed':True,'files':len(files),'examplesValidated':example_count,'checks':['content-only boundary','local documentation links','JSON syntax/schema','skill references','image/vector/font formats','asset dimensions','checksum manifest when present'],'agentExecution':False}))
