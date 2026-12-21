"""Only user-issued actions exposed by the game telemetry service."""
# Each confirmed intent is one explicit, idempotent action or a single request.
TARGETS={
 'gear down':('v_deploy_landing_system','gear',3),'gear up':('v_retract_landing_system','gear',1),
 'vtol on':('v_vtol_on','vtol',3),'vtol off':('v_vtol_off','vtol',1),
 'lights on':('v_lights_on','lights',True),'lights off':('v_lights_off','lights',False),
 'doors open':('v_open_all_doors','doors',1),'doors closed':('v_close_all_doors','doors',2),
 'doors locked':('v_lock_all_doors','locks',2),'doors unlocked':('v_unlock_all_doors','locks',1),
 'request landing':('v_atc_request',None,None),'ping':('v_invoke_ping',None,None)}
TARGETS['quantum mode']=('v_set_quantum_mode',None,None)
ACTIONS=['v_toggle_landing_system','v_vtol_toggle','v_lights','v_toggle_all_doors',
         'v_toggle_all_doorlocks','v_ifcs_speed_limiter_toggle','v_invoke_ping','v_atc_request','v_starmap']
ACTIONS.extend(v[0] for v in TARGETS.values() if v[0] not in ACTIONS)
