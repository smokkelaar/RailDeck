"""Hand-selected InputValue steps for known drivable actors.

The caller still checks the exact child, writable endpoint and current value.
Missing roles use keyboard controls. No emergency or cut-out step is offered.
"""

import re
import german_cabs

def _actor_name(actor):
    name=str(actor or '').rstrip("'").rsplit('.',1)[-1].rsplit('/',1)[-1]
    return re.sub(r'(_C)_\d+$',r'\1',name)

_profiles = {}
_coast = {}


def _steps(n):
    return tuple(i / n for i in range(n + 1))


def _bind(models, *, combined=None, power=None, brake=None, coast=0.):
    roles = {"CombinedHandle": combined, "Throttle": power, "TrainBrake": brake}
    for model in models.split():
        actor = model + "_C" if model.endswith("_RVM") else f"RVM_{model}_C"
        _profiles[actor] = {key: pair for key, pair in roles.items() if pair}
        if combined:
            _coast[actor] = coast


# Combined handles: full service through coast to maximum traction.
_bind("ZGN_NS_SNG3_Cab_mBk ZGN_NS_SNG3_Cab_mABk",
      combined=("MasterController", tuple(i / 10 for i in range(-9, 11))))
# On these models zero means emergency. All service steps stay at or above .1.
_bind("""MKN_DB_BR425_Cab_Base MKN_DB_BR425_RearCab
         SBN_OBB_4024_T1 SBN_OBB_4024_T2""", coast=.5,
      combined=("MasterController", (.1, .14, .18, .22, .26, .3, .34, .38, .405,
                                     .5, .59, .64, .69, .74, .79, .84, .89, .94, 1.)))
_bind("TTC_Class323_DMS_A TTC_Class323_DMS_B",
      combined=("PowerBrakeHandle", (-.6, -.4, -.2, *_steps(4))))
VOYAGER_MIN_BRAKE = -.2
VOYAGER_MAX_BRAKE = -.75
_bind("RIV_XC_Class220_DMSL RIV_XC_Class220_DMF",
      combined=("MasterController", (VOYAGER_MAX_BRAKE, -.65, -.55, -.45, -.35, VOYAGER_MIN_BRAKE, *_steps(4))))
_bind("""RIV_GWR_Class802_09_L_DPTF RIV_GWR_Class802_09_L_DPTF_5Car
         RIV_GWR_Class802_01_A_DPTS RIV_GWR_Class802_01_A_DPTS_5Car""",
      combined=("PowerHandle(IrregularLever)", (-.9, -.8, -.7, -.6, -.5, -.4, -.25,
                                                *_steps(4))))
_talent = (-.95, -.85, -.75, -.65, -.55, -.45, -.35, -.2,
           0., .2, .3, .4, .5, .6, .7, .8, .9, 1.)
_bind("DLG_DB_BR442_T1 DLG_DB_BR442_T2", combined=("ThrottleAndBrake", _talent))
_bind("DRA_DB_BR442_T1 DRA_DB_BR442_T2 KAH_DB_BR442_T1 KAH_DB_BR442_T2",
      combined=("ThrottleAndBrake (Irregular Lever)", _talent))
# Keep shutdown, emergency, pneumatic service and lap off the physical axes.
TUBE_BRAKES=(-1.,-.7777,-.6666,-.5555,-.4444)
TUBE_SWITCHES={
    'TubeKey':('ControlSwitchKey',(0,1)),
    'TubeControl':('ControlSwitch',(0,1)),
    'TubeDirKey':('DirectionSelectorKey',(0,1)),
    'TubeDirection':('DirectionSelectorSwitch',(-.3333,0,.3333,.66,1)),
    'TubeDeadman':('DeadmansHandleButton',(0,1)),
}


def tube_parked(p,d):
    return p.get('short')=='LU 1972' and d.get('TubeBrake' if d.get('demo') else 'CombinedHandle',0)<-.46


def service_end(p,d,name):
    """Return full service only on handles where the next stop is emergency."""
    if d.get('demo') or p.get('icm') or p.get('short') in ('LU 1972','8F TTC'):
        return None
    levels=d.get('_handles',{}).get(name)
    if not levels:return None
    if name=='CombinedHandle':return levels[0]
    if name=='TrainBrake' and p['short'] not in VALVE_STOPS and p['short'] not in LAP_BRAKES:
        return levels[-1]
    return None


def beyond_service(name,limit,value):
    if limit is None or type(value) not in (int,float):return False
    return value<limit-.02 if name=='CombinedHandle' else value>limit+.02


def needs_brake_reset(p,d,name):
    return beyond_service(name,service_end(p,d,name),d.get(name))


def valve_not_released(p,d):
    """The BR 111 brake valve can remain applied with the handle in Running."""
    demand=d.get('ValveDemand')
    return (p['short']=='BR 111' and not d.get('demo')
            and type(d.get('TrainBrake')) in (int,float) and abs(d['TrainBrake']-.1)<.001
            and type(demand) in (int,float) and demand>=.01)


_bind("BKR_LUL_72Stock_DM_Mk2_32 BKR_LUL_72Stock_DM_Mk2_35",
      combined=("TractionBrakeController", tuple(i * .1111 for i in range(-4, 4))))

# Independent controls. The first brake step is the normal driving position,
# excluding sprung fill/overcharge and bypass where present.
_bind("ZGN_NS_ICMm3_sBk ZGN_NS_ICMm3_mBfk",
      power=("Throttle", _steps(11)),
      brake=("TrainBrake", (.3, .4, .467, .534, .601, .668, .735, .8)))
_traction = (0., .1, .19, .28, .37, .46, .55, .64, .73, .82, .91, 1.)
_min_axis = (0., .05, *_steps(10)[1:])
# Input .10 is the Min detent, independent of Off. On the ICE T the
# interpolated output then goes through (.15, 10%) and (1, 100%).
_ice_axis = (0., .05, *(.1+(v-.15)*.9/.85 for v in _traction[2:]))

def traction_scale(train,steps):
    """Physical pickup positions for cabs with a separate Min detent."""
    if steps!=_traction:return ()
    if train=='ICE T':return _ice_axis
    if train in ('ICE 3M','BR 146.2','146 TTC','DB 766','766 TTC','BR 185.2','BR 185.5','ÖBB 1116'):
        return _min_axis
    return ()

_db_brake = (.1, .2, .275, .35, .425, .5, .575, .65, .725, .8)
_bind("""DLG_DB_766pbzfa DRA_DB_766pbzfa MKN_DB_766pbzfa
         EU_DB_766pbzfa TTC_Doppelstock_766pbzfa""",
      power=("Throttle", _traction), brake=("TrainBrake", _db_brake))
_bind("""DLG_DB_BR146-2 DRA_DB_BR146-2 TTC_BR146 DLG_DB_BR185
         MKN_DB_BR185 DRA_MRCE_BR185-5 SBN_OBB_1116""",
      power=("Throttle_{cab}", _traction), brake=("TrainBrake_{cab}", _db_brake))
_bind("""DLG_DB_BR411_TW_0 DLG_DB_BR411_TW_5
         KAH_DB_ICE3M_EndCar-0 KAH_DB_ICE3M_EndCar-5
         MKN_DB_ICE3M_EndCar-0 MKN_DB_ICE3M_EndCar-5""",
      power=("Throttle", _traction), brake=("TrainBrake", tuple(.09*i for i in range(10))))
# The 143 has a speed selector. The 111 has a run-up/hold controller.
_bind("DLG_DB_BR143", brake=("DriversBrake_{cab}", (.1, .275, .3375, .4, .4625, .525, .5875, .65, .75)))
# Skip .2 (valve off) in the DRA service range.
_bind("DRA_DB_BR143", brake=("DriversBrake_{cab}", (.1, .3, .3625, .425, .4875, .55, .6125, .675, .7375, .8)))
_bind("MKN_DB_BR111", brake=("TrainBrake_{cab}", (.1, .3, .3833, .4666, .5499,
                                                   .6332, .7165, .8)))
_bind("TFW_Class150_DMS TFW_Class150_DMSL GWR_Class150_DMS GWR_Class150_DMSL",
      power=("Throttle_IrregularLever", tuple(round(i/7, 4) for i in range(8))),
      brake=("TrainBrake_IrregularLever", (0., .25, .5, .75)))
_bind("SEH_EWS_Class66", power=("Throttle_{cab}", _steps(8)))
_bind("TTC_8F_Engine", power=("Regulator", _steps(10)), brake=("VacuumBrake", _steps(10)))

# Automatic train brakes stop at full service. A dynamic brake on the power
# handle is not a substitute for the automatic train brake.
_diesel = ("Throttle", _steps(8))
_master = ("MasterController", _steps(8))
_service = (0., .125, .23, .3, .38, .46, .53, .59, .65)
# Discrete brake-valve detents beyond full service, never on a controller axis.
# Some consists spawn between detents. Retain the actual rest value for readback.
VALVE_STOPS={
    'HSP46':(.8,.9), 'CTC-3':(.7,.85), 'CTC-5':(.7,.85), 'F40PH':(.7,.85),
    'Arrow III':(.7,.85), 'AC4400':(.7,.8), 'GP38-2':(.7,.9), 'SD40-2':(.7,.9),
    'Rotem':(.55,.9), 'Palm Cloud':(.55,.9), 'SD40 TTC':(.7,.8),
}
_bind("BPE_MBTA_SingleDeck_V2_CabCar BOW_MBTA_SingleDeck_CabCar",
      power=_diesel, brake=("AutomaticBrake_26C", _service))
_bind("BPE_MBTA_DoubleDeckCars_CabCar BOW_MBTA_DoubleDeckCars_CabCar",
      power=_master, brake=("AutomaticBrake", _service))
_bind("BPE_MBTA_HSP46 BOW_MBTA_HSP46",
      power=_master, brake=("AutomaticBrake", (0., .125, .2, .28, .36, .44, .52, .6, .7)))
_bind("BOW_MBTA_F40PH-3C GP38-2_RVM GP38-2_YN2 SD40-2_RVM SD40-2_YN2",
      power=_diesel, brake=("AutomaticBrake", _service))
_bind("TTC_SD40-2", power=("Throttle", (0., .13, *_steps(8)[2:])),
      brake=("AutomaticBrake", _service))
_bind("MPB_TR_RotemCars_CabCar MPB_TR_RotemCars_PalmCloudCabCar",
      brake=("AutomaticBrake", (0., .075, .13, .18, .24, .3, .36, .4, .45)))
_bind("AC4400CW_RVM AC4400CW_YN2",
      brake=("AutomaticBrake", (0., .2, .25, .3, .35, .4, .45, .5, .55, .6)))
_bind("MRT_NJT_ArrowIII_B_Car MRT_NJT_ArrowIII_CabCarBase",
      brake=("AutomaticBrake_26C", _service))
LAP_BRAKES={'ALP-46','ALP-45DP','NJT ML'}
_bind("MRT_NJT_ALP45DP TTC_NJT_BiLevels_CabCar",
      brake=("AutomaticBrake",(0,.2,.4,.6)))
_bind("MRT_NJT_ALP-46",brake=("AutomaticBrake_{cab}",(0,.2,.4,.6)))

# These throttles also have a dynamic brake area. Never use that area as
# the service brake. Keep power blocked until the handle is in its power range.
SHARED_POWER = {
    'RVM_MRT_NJT_ALP-46_C':('PowerHandle_{cab}',(.515,.555,.61,.665,.72,.775,.83,.885,.94,.995,1.)),
    'AC4400CW_RVM_C': ('ThrottleAndBrake',tuple(i/10 for i in range(2,11))),
    'RVM_AC4400CW_YN2_C': ('ThrottleAndBrake',tuple(i/10 for i in range(2,11))),
    'RVM_MPB_TR_RotemCars_CabCar_C': _master,
    'RVM_MPB_TR_RotemCars_PalmCloudCabCar_C': _master,
    'RVM_MRT_NJT_ALP45DP_C': ('MasterController',_steps(10)),
    'RVM_TTC_NJT_BiLevels_CabCar_C': ('MasterController',_steps(10)),
}
for actor,control in SHARED_POWER.items():
    _profiles.setdefault(actor,{})['Throttle']=control


def guarded_power(actor):
    return SHARED_POWER.get(_actor_name(actor))


def in_power_range(control,value):
    steps=control[1]
    tolerance=.006 if control[0]=='PowerHandle_{cab}' else .001
    return type(value) in (float,int) and steps[0]-tolerance<=value<=steps[-1]+.001


# A single physical lever, two different operating ranges. The automatic
# train brake and TSC-X brake axis stay independent of these positions.
_ac44=(.2,-.2,-.3,-.4,-.5,-.6,-.7,-.8,-.9,-1.)
_rotem=(0.,-.15,-.4,-.5,-.6,-.7,-.8,-.9,-1.)
SETUP_NEEDS_DIRECTION=('AC4400','Rotem','Palm Cloud')
_njt=tuple(-i/10 for i in range(11))
SHARED_BRAKE={
    'RVM_MRT_NJT_ALP-46_C':(.515,.475,.44,.385,.33,.275,.22,.165,.11,.055,0.),
    'AC4400CW_RVM_C':_ac44, 'RVM_AC4400CW_YN2_C':_ac44,
    'RVM_MPB_TR_RotemCars_CabCar_C':_rotem,
    'RVM_MPB_TR_RotemCars_PalmCloudCabCar_C':_rotem,
    'RVM_MRT_NJT_ALP45DP_C':_njt,
    'RVM_TTC_NJT_BiLevels_CabCar_C':_njt,
}


def shared_brake(d):
    """Only enable an identified, calibrated handle on the active desk."""
    actor=_actor_name(d.get('class'))
    seat=d.get('_id')
    if (d.get('demo') or actor not in SHARED_BRAKE or not isinstance(seat,tuple)
            or len(seat)!=4 or _actor_name(seat[1])!=actor):return ()
    node,steps=SHARED_POWER[actor]
    if ('{cab}' in node and seat[3] not in ('F','B')
            or d.get('_nodes',{}).get('Throttle')!=node.format(cab=seat[3])
            or d.get('_handles',{}).get('Throttle')!=steps):return ()
    return SHARED_BRAKE[actor]


def brake_index(steps,value,output=None):
    if type(value) not in (float,int):return None
    for index,notch in enumerate(steps):
        # The ALP-46 lever can settle at .510 for an idle command of .515.
        if abs(value-notch)<(.006 if notch==.515 else .001):return index
    # Keyboard and mouse input can leave the ALP-46 handle between the
    # calibrated values. Require the exact cab notch as a second reading.
    if (steps==SHARED_BRAKE['RVM_MRT_NJT_ALP-46_C'] and 0<=value<=.475
            and type(output) in (float,int) and output in range(-10,0)):
        index=int(-output)
        if abs(value-steps[index])<.016:return index
    return None


def shared_label(steps,index):
    if index is None:return 'Geen stand'
    if not index:return 'Los'
    if steps in (_rotem,_ac44):
        if index==1:return 'Setup'
        if steps==_rotem:return f'{.01+.99*(index-2)/(len(steps)-3):.0%}'
        index-=1
    return f'B{index}'


def _independent(actors,values,node='IndependentBrake'):
    for actor in actors.split():
        _profiles.setdefault(actor,{})['LocoBrake']=(node,values)


# Use release as the lower endpoint, excluding bail-off.
_independent('GP38-2_RVM_C RVM_GP38-2_YN2_C SD40-2_RVM_C RVM_SD40-2_YN2_C RVM_TTC_SD40-2_C',
             tuple(.25+.75*i/8 for i in range(9)))
_independent('AC4400CW_RVM_C RVM_AC4400CW_YN2_C',tuple(i/10 for i in range(2,11)))
_independent('RVM_MRT_NJT_ALP45DP_C',tuple(i/10 for i in range(1,11)))
_independent('RVM_MRT_NJT_ALP-46_C',tuple(i/10 for i in range(1,11)),'IndependentBrake_{cab}')
_independent('RVM_BPE_MBTA_HSP46_C RVM_BOW_MBTA_HSP46_C RVM_BOW_MBTA_F40PH-3C_C',
             (0.,*(.125+.875*i/8 for i in range(1,9))))


def for_cab(actor: str, cab: str) -> dict:
    """Return fresh role -> (exact node, ordered input steps) for this cab."""
    if _actor_name(actor) in ('RVM_TFW_Class153_PRM_C','RVM_TFW_Class153_PRMLite_C') and cab in ('L','S'):
        return {'Throttle':(cab+'_Throttle_IrregularLever',tuple(round(i/7,4) for i in range(8))),
                'TrainBrake':(cab+'_TrainBrake_IrregularLever',(0.,.25,.5,.75))}
    return {role: (node.format(cab=cab), steps)
            for role, (node, steps) in _profiles.get(_actor_name(actor), {}).items()
            if "{cab}" not in node or cab in ("F", "B")} | german_cabs.for_cab(actor,cab)


def neutral(actor: str) -> float:
    """Coasting input for an actor's CombinedHandle, if present."""
    return _coast.get(_actor_name(actor), 0.)


STEAM_CUTOFF=(-1,0,1)+tuple(i/15 for i in range(-14,15) if i)

def direction_controls(train, cab, actor=''):
    """Direct reverser positions, always reverse, neutral, forward, then optional off.

    Only use a known desk. The game can expose both ends of a locomotive and
    door-panel keys that must never be treated as driving keys.
    """
    def pair(node, key, stops):
        controls={'Reverser':(node,stops)}
        if key:controls['MasterKey']=(key,(0,1))
        return controls

    if train=='LU 1972':return dict(TUBE_SWITCHES)
    if train=='8F TTC' and _actor_name(actor)=='RVM_TTC_8F_Engine_C':
        # The winding lever returns to zero after each turn. The separate
        # RailDriver input accepts a signed target for the wheel instead.
        return pair('Reverser_RailDriver',None,STEAM_CUTOFF)
    if train in ('ICE 3M','ICE T'):return pair('Reverser',None,(0,.5,1))
    if train=='BR 425':
        return pair('Reverser',None,(0,.66,1,.33))
    if train=='ÖBB 4024':
        # 0 on the master switch uncouples. Offer only Off and Active.
        return {**pair('Reverser','CabActivationKey',(0,.5,1)),
                'CabEnable':('CabActivationSwitch',(.5,1)),
                'BrakeHandle':('TrainBrakeHandle',(0,1)),
                'BrakeValve':('TrainBrake',(0,.5))}
    if train=='BR 442':
        # TSW actually spells this component "Level" on the DRA and KAH units.
        node='Reverser' if _actor_name(actor).startswith('RVM_DLG_') else 'Reverser (Irregular Level)'
        return pair(node,None,(0,.5,1))
    if train=='Arrow III':
        return {'ArrowPlug':('ControlPlug',(0,1)),
                'ArrowHandle':('Throttle',tuple(n/5 for n in range(-5,6)))}
    if train in ('ÖBB 1116','BR 146.2','BR 185.2','BR 185.5','146 TTC') and cab in ('F','B'):
        controls=pair('Reverser_'+cab,'ReverserHandle_'+cab,(0,.66,1,.33))
        controls['DynamicBrake']=('DynamicBrake_'+cab,_db_brake)
        return controls
    if train in ('DB 766','766 TTC'):
        # TSW calls the separate brake key MasterKey on this driving trailer.
        return {**pair('Reverser','ReverserHandle',(0,.666,1,.3333)),
                'BrakeCutIn':('MasterKey',(0,1)), 'DynamicBrake':('DynamicBrake',_db_brake)}
    if train in ('153 PRM','153 Lite') and cab in ('L','S'):
        return pair(cab+'_Reverser_IrregularLever',cab+'_MasterSwitch_IrregularLever',(.25,.5,.75,0))
    if train in ('GWR 150/2','TfW 150/2'):
        return pair('Reverser_IrregularLever','MasterKey_IrregularLever',(.25,.5,.75,0))
    if train=='XC 220':
        return pair('Reverser','MasterKey',(0,.333,.666,1))
    if train in ('802 ×5','802 ×9'):
        return pair('Reverser(IrregularLever)','MasterKey(SimpleLever)',(0,.3333,.6666,1))
    if train=='323 TTC':
        return pair('Reverser','MasterKey',(0,.333,.667,1))
    if train=='66 TTC' and cab in ('F','B'):
        # A spring-centred brake valve changes pressure over time. Do not
        # present the end stops as absolute brake percentages on the TSC-X.
        return {**pair('Reverser_'+cab,'ReverserHandle_'+cab,(-1,0,1)),
                'BrakeRocker':(cab+'_AutoBrake (Irregular Lever)',(-1,0,1))}
    if train in ('CTC-3','CTC-5'):
        # The key-out position is on the selector itself.
        return pair('Reverser',None,(0,.333,.667,1) if train=='CTC-3' else (0,.33,.66,1))
    if train=='HSP46':
        return pair('ReverserLever','ReverserHandle',(0,.5,1))
    if train=='F40PH':
        return pair('Reverser','ReverserHandle',(0,.5,1))
    # The GP38-2 reports normalised 0.5 in neutral but accepts signed
    # input. The real notch range is -1 to 1, including with the key out.
    if train in ('GP38-2','SD40-2','SD40 TTC','Rotem','Palm Cloud'):
        return pair('Reverser','ReverserHandle',(-1,0,1))
    if train=='AC4400':
        return pair('Reverser',None,(-1,0,1))
    if train=='ALP-46' and cab in ('F','B'):
        return pair('Reverser_'+cab,'ReverserHandle_'+cab,(.333,.666,1,0))
    if train in ('ALP-45DP','NJT ML'):
        return pair('Reverser','ReverserHandle',(.33,.66,1,0))
    return german_cabs.direction_controls(train,cab,actor)
