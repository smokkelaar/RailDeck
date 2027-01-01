"""Only interpolate calibrated analogue bands, never detented brake valves."""
from functools import lru_cache
from math import isfinite
import handles

CONTINUOUS = {
    'ICMm 3': ('power',), '8F TTC': ('power',),
    'SNG 3': ('power','brake'), '802 ×5': ('brake',), '802 ×9': ('brake',),
    'BR 425': ('power',), 'ÖBB 4024': ('power',),
    'BR 442': ('power',),
    **{s:('power',) for s in ('ICE T','ICE 3M','BR 146.2','146 TTC','DB 766',
                               '766 TTC','BR 185.2','BR 185.5','ÖBB 1116')}
}

@lru_cache(maxsize=96)
def grid(train, role, steps, demo):
    if role not in CONTINUOUS.get(train,()) or len(steps)<2:return ()
    if not demo and (train in ('SNG 3','802 ×5','802 ×9') and role=='brake'
                     and (steps[0]!=0 or steps[-1]!=-.9)):return ()
    low,high=steps[0],steps[-1]
    if not demo and train=='ICMm 3':return ()  # R, S, SZ, P and PZ detents
    if demo or train in ('8F TTC','SNG 3'):
        start=low
    elif train in ('802 ×5','802 ×9'):
        # The first quarter is a detent. Do not invent 1..24% here.
        return (-.25,)+tuple(round(-.25-(i-25)*.65/75,6) for i in range(26,101))
    elif train in ('BR 425','ÖBB 4024','BR 442'):
        start=steps[1]
    elif handles.traction_scale(train,steps):
        if train=='ICE T':
            return tuple(round(.15+(i-10)*.85/90,6) for i in range(10,101))
        start=.1
    else:return ()
    return (low,)+tuple(round(start+(high-start)*i/100,6) for i in range(1,101))

@lru_cache(maxsize=64)
def inputs(train,name,steps,coast):
    # Rebuild from confirmed cab bindings, not from a key's requested value.
    if name=='Throttle':return grid(train,'power',steps,False)
    if name!='CombinedHandle' or coast not in steps:return ()
    i=steps.index(coast)
    return (grid(train,'power',steps[i:],False)
            +grid(train,'brake',steps[:i+1][::-1],False))

def position(levels, value):
    if type(value) not in (int,float) or not isfinite(value):return None
    if not min(levels)-.0001<=value<=max(levels)+.0001:return None
    return min(range(len(levels)),key=lambda i:abs(levels[i]-value))

def percent(levels, pos):
    return pos+101-len(levels)
