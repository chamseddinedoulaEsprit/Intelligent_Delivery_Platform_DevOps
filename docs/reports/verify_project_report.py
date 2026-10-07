"""Check documentation against frozen catalogue, images and campaign evidence."""
import json
import re
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]

class CheckHTML(HTMLParser):
    def __init__(self):
        super().__init__();self.ids=set();self.anchors=[];self.images=[];self.tables=0
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if 'id' in attrs:
            assert attrs['id'] not in self.ids
            self.ids.add(attrs['id'])
        if tag=='a' and attrs.get('href','').startswith('#'):self.anchors.append(attrs['href'][1:])
        if tag=='img':self.images.append(attrs['src'])
        if tag=='table':self.tables+=1

def verify():
    report=ROOT/'docs/RAPPORT_PROJET_IDP_20261005.md'
    text=report.read_text(encoding='utf-8')
    manifest=json.loads((ROOT/'lab/results/review-v2-20261005/final01/manifest.json').read_text())
    ideas=re.findall(r'^#### ([1-4]\.\d{2}) —',text,re.M)
    assert len(ideas)==31 and set(ideas)==set(manifest['profiles'])
    assert len(re.findall(r'^\*\*Sélectionnée · Agent',text,re.M))==16
    assert len(re.findall(r'^\*\*Secours · Agent',text,re.M))==15
    for p in manifest['profiles']:
        for version,prefix in [('v1','idp-idea-'),('v2','idp-review-')]:
            assert prefix+p.replace('.','-')+':'+manifest['profiles'][p][version][:12] in text
    compose=json.loads((ROOT/'lab/compose.json').read_text())
    locked=json.loads((ROOT/'platform_lab/compose.images.lock.json').read_text())
    for service in compose['services']:
        assert compose['services'][service]['image'] in text
        assert locked['services'][service]['image'] in text
    summary=json.loads((ROOT/'lab/results/review-v2-20261005/final01/comparison.json').read_text())
    for v in ('v1','v2'):
        m=summary['versions'][v]
        assert f"{m['decision_correct']}/{m['attempted']}" in text
    assert '<!--' not in text
    parser=CheckHTML();parser.feed(report.with_suffix('.html').read_text(encoding='utf-8'))
    assert set(parser.anchors)<=parser.ids
    assert len(parser.anchors)==45 # 14 chapters + 31 idea cards.
    assert parser.tables>=8
    for image in parser.images:assert (report.parent/image).exists()
    svg=ET.parse(ROOT/'docs/reports/architecture_projet_idp.svg')
    assert svg.getroot().tag.endswith('svg')
    return {'catalogue_cards':31,'selection':{'selected':16,'backup':15},'profile_aliases_verified':62,
            'compose_images_and_local_ids_verified':5,'html_navigation_links':len(parser.anchors),
            'svg_valid_xml':True,'new_model_or_docker_tests':0}

if __name__=='__main__':
    evidence=verify()
    (ROOT/'docs/reports/project_report_crosscheck.json').write_text(json.dumps(evidence,indent=2),encoding='utf-8')
    print(json.dumps(evidence,indent=2))
