"""Profile registry. Speeds are rounded targets for the practice model, in km/h."""
import json
from pathlib import Path
import re

# short name | region | practice model | target | protection | options
# 'combined' uses A/D for both power and service braking on the live deck.
TABLE = {
'NS ICMm3 Koploper': 'ICMm 3|NL|emu|140|ATB|icm',
'NS SNG3 Sprinter': 'SNG 3|NL|emu|160|ATB|combined',
'DB 766.2 DBpbzfa': 'DB 766|DE|cab|160|PZB|',
'DB BR 143': 'BR 143|DE|electric|120|PZB|',
'DB BR 146.2': 'BR 146.2|DE|electric|160|PZB|',
'DB BR 185.2': 'BR 185.2|DE|electric|140|PZB|freight',
'DBB BR 363': 'BR 363|DE|diesel|60|PZB|freight',
'DB BR 411 ICE T': 'ICE T|DE|emu|230|PZB|',
'DB BR 442 Talent 2': 'BR 442|DE|emu|160|PZB|combined',
'DB BR 294': 'BR 294|DE|diesel|80|PZB|freight',
'MRCE BR 185.5': 'BR 185.5|DE|electric|140|PZB|freight',
'DB BR 406 ICE 3M': 'ICE 3M|DE|emu|320|PZB|',
'DB BR 111': 'BR 111|DE|electric|160|PZB|',
'DB BR 425': 'BR 425|DE|emu|160|PZB|combined',
'ÖBB 1116 Taurus': 'ÖBB 1116|AT|electric|230|PZB|',
'ÖBB 4024 Talent': 'ÖBB 4024|AT|emu|140|PZB|combined',
'XC Class 220 Voyager': 'XC 220|GB|dmu|200|AWS|combined',
'TfW Class 153 PRM': '153 PRM|GB|dmu|120|AWS|',
'TfW Class 153 PRM Lite': '153 Lite|GB|dmu|120|AWS|',
'TfW Class 150/2': 'TfW 150/2|GB|dmu|120|AWS|',
'LU 1972 Mk II Tube Stock': 'LU 1972|GB|metro|72|Tripcock|combined',
'GWR Class 802 (5 rijtuigen)': '802 ×5|GB|emu|200|AWS|combined dual',
'GWR Class 802 (9 rijtuigen)': '802 ×9|GB|emu|200|AWS|combined dual',
'GWR Class 150/2': 'GWR 150/2|GB|dmu|120|AWS|',
'MBTA CTC-3': 'CTC-3|US|cab|130|ACSES|',
'MBTA HSP46': 'HSP46|US|diesel|160|ACSES|',
'MBTA Rotem CTC-5': 'CTC-5|US|cab|130|ACSES|',
'MBTA F40PH-3C': 'F40PH|US|diesel|150|ACSES|',
'NJT ALP-46': 'ALP-46|US|electric|160|ACSES|',
'NJT Arrow III': 'Arrow III|US|emu|130|ACSES|',
'NJT ALP-45DP': 'ALP-45DP|US|electric|160|ACSES|dual',
'NJT Multi-Level Cab Car': 'NJT ML|US|cab|160|ACSES|',
'CSX AC4400CW YN3b': 'AC4400|US|diesel|110|Alerter|freight',
'CSX AC4400CW YN2': 'AC4400|US|diesel|110|Alerter|freight',
'CSX GP38-2 YN3b': 'GP38-2|US|diesel|105|Alerter|freight',
'CSX GP38-2 YN2': 'GP38-2|US|diesel|105|Alerter|freight',
'CSX SD40-2 YN3b': 'SD40-2|US|diesel|105|Alerter|freight',
'CSX SD40-2 YN2': 'SD40-2|US|diesel|105|Alerter|freight',
'Tri-Rail Rotem Bi-Level Cab Car': 'Rotem|US|cab|130|Alerter|',
'Tri-Rail Rotem Bi-Level Palm Cloud': 'Palm Cloud|US|cab|130|Alerter|',
'DABpbzfa 766 TTC': '766 TTC|DE|cab|160|PZB|',
'BR 146.2 TTC': '146 TTC|DE|electric|160|PZB|',
'Class 323 TTC': '323 TTC|GB|emu|145|AWS|combined',
'Class 66 TTC': '66 TTC|GB|diesel|120|AWS|freight',
'Stanier 8F TTC': '8F TTC|GB|steam|80|Geen|freight',
'SD40-2 TTC': 'SD40 TTC|US|diesel|105|Alerter|freight'
}

def profile(name, spec):
    short,region,kind,vmax,safety,features=spec.split('|')
    tag=next((x for x in ('YN3b','YN2','TTC') if name.endswith(x)),name.split()[0])
    if tag in ('Stanier','Class','DABpbzfa','SD40-2'):tag='TTC'
    return dict(name=name,short=short,tag=tag,region=region,kind=kind,vmax=int(vmax),
                safety=safety,aliases=[],routes=[],
                **{f:f in features.split() for f in ('combined','freight','icm','dual')})

GROUPS={'NL':'Nederland','DE':'Duitsland','AT':'Oostenrijk','GB':'Britannië','US':'Amerika'}
CATALOG=[profile(name,spec) for name,spec in TABLE.items()]
UNKNOWN=profile('Onbekend type','Basis|–|emu|140|Beveilig.|')
BY_NAME={p['name']:p for p in CATALOG}
BY_CLASS={}
for row in json.loads(Path(__file__).with_name('inventory.json').read_text('utf-8-sig')):
    p=BY_NAME[row['name']]
    if row['dlc'] not in p['routes']:p['routes'].append(row['dlc'])
    for alias in row['aliases']:
        if alias.endswith('_C') and 'RVM' in alias:
            key=alias.casefold()
            if key in BY_CLASS and BY_CLASS[key] is not p:raise ValueError(alias)
            BY_CLASS[key]=p
            if alias not in p['aliases']:p['aliases'].append(alias)

def identify(actor):
    # No partial match, e.g. a cab ending in 153 must not match 153 Lite.
    key=str(actor or '').rstrip("'").rsplit('.',1)[-1].rsplit('/',1)[-1]
    return BY_CLASS.get(re.sub(r'(_C)_\d+$',r'\1',key,flags=re.I).casefold(),UNKNOWN)
