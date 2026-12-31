"""One physical key for one control of the SNG's enlarged destination display.

TSW reports manual mode but its destination number can still refer to the
timetable. Do not infer the destination printed on a specific unit from it.
"""
import string
from layout import Key, nav, kb

PAGES = {'pis':'Bestemming', 'pis_letters':'Letters', 'pis_results':'Stations'}
FIELDS = {
    'pis_screen':('Player.Function.IsViewingDigitalDisplay','ReturnValue'),
    'pis_cursor':('Player.Function.IsControllingCursor','ReturnValue'),
    'pis_manual':('CurrentDrivableActor/DestinationOverride.Function.DestinationOverride_GetOverridden',
                  'bIsOverridden'),
}


def points():
    # Coordinates relative to the centre of a 480 high game viewport. The
    # enlarged 4:3 display scales with viewport height, not monitor width.
    points = {'unit1':(467,203), 'unit2':(589,203), 'unit3':(710,203),
              'edit':(444,305), 'restore':(560,305), 'close':(771,72),
              'blank':(389,114), 'backspace':(240,78)}
    for index,letter in enumerate(string.ascii_uppercase, 1):
        row,col=divmod(index,3)
        points['letter:'+letter]=(240+44*col,78+42.3*row)
    for index in range(24):
        row,col=divmod(index,6)
        points['result:'+str(index+1)]=(387+72*col,118+41*row)
    return {name:((x-512)/480,(y-270)/480) for name,(x,y) in points.items()}


TARGETS=points()


def ready(data):
    return (data.get('pis_screen') is True and data.get('pis_cursor') is True
            and isinstance(data.get('speed'),(int,float)) and abs(data['speed'])<.08)


def page(which,d,emergency):
    demo=d.get('demo',False)
    keys=[Key('')]*32
    keys[31]=emergency
    keys[0]=nav('Menu','menu','menu','yellow') if which=='pis' else nav('Terug','train','pis','yellow')
    letters=nav('A – Z','key','pis_letters','purple',detail='Letters')
    results=nav('Stations','map','pis_results','green',detail='Kiezen')
    def target(label,icon,code,detail='',tone='cyan',active=False):
        if not ready(d):return Key(label,icon,'gray',(),'Sta stil' if abs(d.get('speed') or 0)>=.08 else 'Open PIS')
        return Key(label,icon,tone,('pis',code),detail,active)

    if which=='pis':
        source={True:'Handmatig',False:'Automatisch'}.get(d.get('pis_manual'),'Onbekend')
        keys[1]=Key('Bron','link','green',(),source)
        keys[2]=Key('Scherm','hud','green' if ready(d) else 'orange',(),
                    'Actief' if ready(d) else 'Open PIS',ready(d))
        if not demo and not d.get('pis_screen'):
            keys[3]=kb('Cabine','camera','1','blue','Eerst')
            keys[4]=kb('Links','left','LEFT','blue','3 keer')
            keys[5]=Key('Klik PIS','check','yellow',(),'In TSW')
        keys[6:8]=[letters,results]
        selected=d.get('pis_selected',())
        for i,title in enumerate(d.get('pis_units',('Vak 1','Vak 2','Vak 3'))[:3],1):
            keys[7+i]=target('Stel '+str(i),'train','unit'+str(i),title,'yellow',i in selected)
        keys[11]=target('Wijzigen','key','edit','Dan A – Z','green')
        keys[12]=target('Herstellen','reset','restore','Auto','orange')
        keys[13]=target('Sluiten','reset','close','Zoeken')
        keys[14]=target('Niet inst.','stop','blank','Leeg veld','orange')
        keys[16]=nav('Rijden','train','rijden')
        keys[17]=nav('Beveiliging','warning','safety')
        keys[18]=nav('Cabine','seat','cabine')
        keys[19]=nav('Licht','light','licht')
    elif which=='pis_letters':
        for i,letter in enumerate(string.ascii_uppercase,1):
            keys[i]=target(letter,'','letter:'+letter)
        keys[27]=target('Wis','left','backspace',d.get('pis_query',''),'orange')
        keys[28]=target('Sluiten','reset','close')
        keys[29]=target('Niet inst.','stop','blank','Leeg veld','orange')
        choices=d.get('pis_choices',())
        keys[30]=(target(choices[0],'map','result:1','Kiezen','green') if demo and len(choices)==1 else results)
    else:
        keys[7]=letters
        options=d.get('pis_choices',())
        for i in range(24):
            row,col=divmod(i,6)
            if demo and i>=len(options):continue
            label=options[i] if demo else str(i+1)
            keys[1+8*row+col]=target(label,'','result:'+str(i+1),'Rij '+str(row+1),'green')
        keys[8]=target('Wis','left','backspace',d.get('pis_query',''),'orange')
        keys[16]=target('Sluiten','reset','close')
        keys[24]=nav('Menu','menu','menu','yellow')
    return keys
