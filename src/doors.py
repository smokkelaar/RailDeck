"""Door release controls for cabs with vehicle-relative or side-specific buttons."""

SPRINTERS=('153 PRM','153 Lite','TfW 150/2','GWR 150/2')
INTERCITY=('802 ×5','802 ×9')
TRAINS=SPRINTERS+INTERCITY
RELEASE=('ReleaseLeft','ReleaseRight')
SIDED_CLOSE=('CloseLeft','CloseRight')
BUTTONS=(*RELEASE,*SIDED_CLOSE,'DoorClose')
ENDS=('FL','BL','FR','BR')
PAGE_KEYS=(4,5)


def controls(train,side):
    if train in INTERCITY:
        names=('DoorRelease_Left(PushButton)','DoorRelease_Right(PushButton)',
               'DoorCloseInterlock_L(PushButton)','DoorCloseInterlock_R(PushButton)')
        roles=RELEASE+SIDED_CLOSE
    elif train in SPRINTERS:
        if train.startswith('153') and side not in ('L','S'):return {}
        left,right=('R','L') if train.startswith('153') and side=='S' else ('L','R')
        names=(f'PassDoorRelease_{left}_PushButton',f'PassDoorRelease_{right}_PushButton',
               'PassDoorClose_PushButton')
        roles=(*RELEASE,'DoorClose')
    else:return {}
    return {role:(node,(1,0)) for role,node in zip(roles,names)}


def feedback(train,side,actor):
    if not controls(train,side):return {}
    short_unit=train.startswith('153')
    prefix='Door_Passenger_' if short_unit else 'PassengerDoor_'
    fields={'Door'+end:(actor+'/'+prefix+end+'.InputValue','InputValue') for end in ENDS}
    fields['DoorInterlock']=(actor+'.Function.GetDoorInterlockState',
                             'HasInterlock?' if short_unit else 'HasInterlock')
    return fields


def positions(train,side,read):
    """Report each side as seen from the driver's seat, never from the map."""
    states=[read('Door'+end) for end in ENDS]
    if not all(type(v) in (float,int) and 0<=v<=1 for v in states):return None
    opened=any(states[:2]),any(states[2:])
    return opened[::-1] if train.startswith('153') and side=='S' else opened


def pair(train,d,page=''):
    """Return two (function, active) pairs or leave the keyboard controls."""
    if d.get('demo') or type(d.get('DoorInterlock')) is not bool:return None
    seat=d.get('_id')
    if not isinstance(seat,tuple) or len(seat)!=4:return None
    functions=controls(train,seat[3])
    if not functions or not all(d.get('_special',{}).get(k)==(1,0) and k in d for k in functions):return None
    sides=positions(train,seat[3],d.get)
    if sides is None:return None
    if d['DoorInterlock'] and not any(sides):
        return tuple((name,False) for name in RELEASE)
    if train in INTERCITY:
        # A release at the other platform must not accompany a close.
        return tuple((name if active else None,active) for name,active in zip(SIDED_CLOSE,sides))
    if page=='deuren' and any(sides):
        # TSW can start a service with the wrong side reported open. Only this
        # page still offers the closed side. Rijden and TSC-X keep closing.
        return tuple(('DoorClose' if active else name,active) for name,active in zip(RELEASE,sides))
    return tuple(('DoorClose',active) for active in sides)


def lock_status(d):
    """A closed door in this car does not prove a locked formation."""
    interlock=not d.get('doors') if d.get('demo') else d.get('DoorInterlock')
    if interlock is False:return 'unlock','orange','Niet vast'
    if interlock is True:return 'lock','green','Op slot'
    return 'warning','gray','Onbekend'


def page(out,p,d,left,right):
    """Live interlock on top, a one-off reading per car below it."""
    from layout import Key,nav,kb
    import time
    icon,tone,detail=lock_status(d)
    out[3]=Key('Vergrend.',icon,tone,(),detail,tone=='orange')
    out[4:6]=[left,right]
    if not d.get('demo') and not left.action and not right.action and d.get('DoorInterlock') is False:
        # Another car can still have an open door, or the guard may be
        # locking up. Never infer the platform side from a trailing car.
        out[4]=kb('Deurmenu','link','TAB','cyan','TSW')
        out[5]=nav('Beveiliging','warning','safety','blue')
    out[6]=nav('Cabine','seat','cabine','blue')
    out[7]=nav('Rijden','train','rijden','cyan')
    out[8:24]=[Key('')]*16
    if d.get('demo'):
        # Only the local practice cab exists. Never fabricate a train scan.
        out[2]=Key('Demo','train','yellow',(),p['short'])
        for i,(tag,title) in enumerate((('L','Links'),('R','Rechts'))):
            opened=any(d.get('PassengerDoor_'+end+tag,0)>.01 for end in 'FB')
            out[8+i]=Key(title,'door'+tag,'orange' if opened else 'green',(),
                         'Open' if opened else 'Dicht',opened)
        return
    speed=d.get('speed')
    if type(speed) not in (int,float) or not abs(speed)<.04:
        out[2]=Key('Deurcheck','reset','gray',(),'Sta stil')
        return
    state=d.get('_door_scan') or {}
    if state.get('identity')!=d.get('_id'):state={}
    indices=state.get('indices',())
    running=state.get('running')
    elapsed=max(0,int(time.monotonic()-state.get('timestamp',0)))
    if running:
        out[2]=Key('Bezig','reset','yellow',(),f"{state.get('done',0)}/{len(indices)}")
    else:
        info=state.get('error') or (f'{elapsed} s' if indices else '')
        out[2]=Key('Ververs' if indices else 'Deurcheck','reset','cyan',('door_scan',),info)
    if state.get('extra'):
        out[6]=Key('Niet getest','warning','orange',(),f"+{state['extra']}")
    for slot,(idx,count) in enumerate(zip(indices[:16],state.get('counts',())),8):
        cab=idx==state.get('drivable')
        title=f'Rijtuig {idx+1}'
        if count is None:
            out[slot]=Key(title,'seat' if cab else 'train','gray',(),'…' if running else 'Onbekend')
        elif count:
            out[slot]=Key(title,'unlock','orange',(),'Open'+' ×'+str(count),True)
        else:
            out[slot]=Key(title,'seat' if cab else 'check','cyan' if cab else 'blue',(),'Dicht')
