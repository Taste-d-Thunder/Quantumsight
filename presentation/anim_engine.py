"""Shared OOXML transition and varied animation timing engine for QuantumSight decks.

Supports:
  - Per-slide transitions ('morph', 'push_r', 'push_u', 'cover_l', 'wipe_r', 'fade')
  - Varied shape entrance effects ('slide_up', 'slide_left', 'slide_right', 'zoom_pop',
    'wipe_r', 'wipe_down', 'fade_only')
  - Continuous quantum ambient animations ('rot', 'pulse')
"""
import re
import shutil
import zipfile
import xml.etree.ElementTree as ET


TRANSITIONS = {
    "morph": (
        '<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
        'xmlns:p159="http://schemas.microsoft.com/office/powerpoint/2015/09/main">'
        '<mc:Choice Requires="p159">'
        '<p:transition spd="med" xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main" p14:dur="850">'
        '<p159:morph option="byObject"/>'
        '</p:transition>'
        '</mc:Choice>'
        '<mc:Fallback xmlns=""><p:transition spd="med"><p:fade/></p:transition></mc:Fallback>'
        '</mc:AlternateContent>'
    ),
    "push_r": '<p:transition spd="med"><p:push dir="r"/></p:transition>',
    "push_u": '<p:transition spd="med"><p:push dir="u"/></p:transition>',
    "cover_l": '<p:transition spd="med"><p:cover dir="l"/></p:transition>',
    "wipe_r": '<p:transition spd="med"><p:wipe dir="r"/></p:transition>',
    "fade": '<p:transition spd="med"><p:fade thruBlk="0"/></p:transition>',
}


class SlideAnimPlan:
    """Collects heterogeneous animations and transition style for a single slide."""

    def __init__(self, transition: str = "fade"):
        self.transition = transition if transition in TRANSITIONS else "fade"
        self.items = []   # list of (shape_id, effect, delay_ms)
        self.rot = []
        self.pulse = []
        self._seen = set()

    def add(self, shapes, effect: str = "slide_up", start: int = 30, step: int = 35, cap: int = 420):
        delay = start
        for shp in shapes:
            if shp is None:
                continue
            spid = shp.shape_id
            if spid in self._seen:
                continue
            self._seen.add(spid)
            self.items.append((spid, effect, delay))
            delay = min(delay + step, cap)
        return self

    def add_rot(self, *shapes):
        for shp in shapes:
            if shp is not None:
                self.rot.append(shp.shape_id)
        return self

    def add_pulse(self, *shapes):
        for shp in shapes:
            if shp is not None:
                self.pulse.append(shp.shape_id)
        return self


def _entrance_xml(spid: int, effect: str, delay: int, next_id) -> str:
    p_id, s_id, a_id = next_id(), next_id(), next_id()
    vis_set = (
        f'<p:set><p:cBhvr><p:cTn id="{s_id}" dur="1" fill="hold">'
        f'<p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
        f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>'
        f'<p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr>'
        f'<p:to><p:strVal val="visible"/></p:to></p:set>'
    )

    if effect == "wipe_r":
        preset_id, sub_id = "22", "8"
        fx = (
            f'<p:animEffect transition="in" filter="wipe(right)"><p:cBhvr>'
            f'<p:cTn id="{a_id}" dur="360"/><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:animEffect>'
        )
    elif effect == "wipe_down":
        preset_id, sub_id = "22", "4"
        fx = (
            f'<p:animEffect transition="in" filter="wipe(down)"><p:cBhvr>'
            f'<p:cTn id="{a_id}" dur="360"/><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:animEffect>'
        )
    elif effect == "zoom_pop":
        preset_id, sub_id = "23", "0"
        m_id = next_id()
        fx = (
            f'<p:animEffect transition="in" filter="fade"><p:cBhvr>'
            f'<p:cTn id="{a_id}" dur="320"/><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:animEffect>'
            f'<p:animScale><p:cBhvr><p:cTn id="{m_id}" dur="320" decel="70000"/>'
            f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr>'
            f'<p:from x="86000" y="86000"/><p:to x="100000" y="100000"/></p:animScale>'
        )
    elif effect == "fade_only":
        preset_id, sub_id = "10", "0"
        fx = (
            f'<p:animEffect transition="in" filter="fade"><p:cBhvr>'
            f'<p:cTn id="{a_id}" dur="280"/><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:animEffect>'
        )
    elif effect in ("slide_left", "slide_right", "slide_up"):
        preset_id, sub_id = "10", "0"
        m_id = next_id()
        if effect == "slide_left":
            attr, start_val = "ppt_x", "#ppt_x-0.042"
        elif effect == "slide_right":
            attr, start_val = "ppt_x", "#ppt_x+0.042"
        else:
            attr, start_val = "ppt_y", "#ppt_y+0.032"
        fx = (
            f'<p:animEffect transition="in" filter="fade"><p:cBhvr>'
            f'<p:cTn id="{a_id}" dur="320"/><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:animEffect>'
            f'<p:anim calcmode="lin" valueType="num"><p:cBhvr additive="base">'
            f'<p:cTn id="{m_id}" dur="320" decel="75000"/>'
            f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>'
            f'<p:attrNameLst><p:attrName>{attr}</p:attrName></p:attrNameLst></p:cBhvr>'
            f'<p:tavLst><p:tav tm="0"><p:val><p:strVal val="{start_val}"/></p:val></p:tav>'
            f'<p:tav tm="100000"><p:val><p:strVal val="#{attr}"/></p:val></p:tav></p:tavLst></p:anim>'
        )
    else:
        preset_id, sub_id = "10", "0"
        fx = (
            f'<p:animEffect transition="in" filter="fade"><p:cBhvr>'
            f'<p:cTn id="{a_id}" dur="280"/><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:animEffect>'
        )

    return (
        f'<p:par><p:cTn id="{p_id}" presetID="{preset_id}" presetClass="entr" presetSubtype="{sub_id}" '
        f'fill="hold" grpId="0" nodeType="withEffect">'
        f'<p:stCondLst><p:cond delay="{delay}"/></p:stCondLst>'
        f'<p:childTnLst>{vis_set}{fx}</p:childTnLst></p:cTn></p:par>'
    )


def build_timing_xml(plan: SlideAnimPlan) -> str:
    ctn_id = 5
    entr_pars = []
    amb_pars = []
    bld_spids = []
    bld_seen = set()

    def next_id():
        nonlocal ctn_id
        val = ctn_id
        ctn_id += 1
        return val

    for spid, effect, delay in plan.items:
        clamped_delay = min(delay, 380)
        entr_pars.append(_entrance_xml(spid, effect, clamped_delay, next_id))
        if spid not in bld_seen:
            bld_seen.add(spid)
            bld_spids.append(spid)

    for spid in plan.rot:
        p_id, r_id = next_id(), next_id()
        amb_pars.append(
            f'<p:par><p:cTn id="{p_id}" presetID="8" presetClass="emph" presetSubtype="0" fill="hold" nodeType="withEffect">'
            f'<p:stCondLst><p:cond delay="0"/></p:stCondLst>'
            f'<p:childTnLst><p:animRot by="21600000"><p:cBhvr override="childStyle">'
            f'<p:cTn id="{r_id}" dur="14000" repeatCount="indefinite" fill="hold"/>'
            f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl><p:attrNameLst><p:attrName>r</p:attrName></p:attrNameLst></p:cBhvr></p:animRot></p:childTnLst></p:cTn></p:par>'
        )

    for spid in plan.pulse:
        p_id, s_id = next_id(), next_id()
        amb_pars.append(
            f'<p:par><p:cTn id="{p_id}" presetID="8" presetClass="emph" presetSubtype="0" fill="hold" nodeType="withEffect">'
            f'<p:stCondLst><p:cond delay="0"/></p:stCondLst>'
            f'<p:childTnLst><p:animScale><p:cBhvr>'
            f'<p:cTn id="{s_id}" dur="4800" repeatCount="indefinite" accel="30000" decel="30000" autoRev="1"/>'
            f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr>'
            f'<p:from x="100000" y="100000"/><p:to x="105000" y="105000"/></p:animScale></p:childTnLst></p:cTn></p:par>'
        )

    if not entr_pars and not amb_pars:
        return ""

    entr_inner = "".join(entr_pars)
    amb_xml = ""
    if amb_pars:
        amb_grp_id = next_id()
        amb_inner = "".join(amb_pars)
        amb_xml = (
            f'<p:par><p:cTn id="{amb_grp_id}" fill="hold">'
            f'<p:stCondLst><p:cond delay="0"/></p:stCondLst>'
            f'<p:childTnLst>{amb_inner}</p:childTnLst></p:cTn></p:par>'
        )

    bld_xml = ""
    if bld_spids:
        bld_entries = "".join(f'<p:bldP spid="{s}" grpId="0" animBg="1"/>' for s in bld_spids)
        bld_xml = f"<p:bldLst>{bld_entries}</p:bldLst>"

    main_seq_inner = ""
    if entr_inner:
        main_seq_inner = (
            '<p:par><p:cTn id="3" fill="hold">'
            '<p:stCondLst><p:cond delay="indefinite"/><p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond></p:stCondLst>'
            '<p:childTnLst>'
            '<p:par><p:cTn id="4" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
            f'{entr_inner}'
            '</p:childTnLst></p:cTn></p:par>'
            '</p:childTnLst></p:cTn></p:par>'
        )

    return (
        '<p:timing><p:tnLst><p:par>'
        '<p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>'
        '<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>'
        f'{main_seq_inner}'
        '</p:childTnLst></p:cTn>'
        '<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
        '<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst>'
        '</p:seq>'
        f'{amb_xml}'
        '</p:childTnLst></p:cTn></p:par></p:tnLst>'
        f'{bld_xml}</p:timing>'
    )


def inject_transitions_and_animations(pptx_path: str, plans: list):
    tmp_path = pptx_path + ".tmp"
    with zipfile.ZipFile(pptx_path, "r") as zin, zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            m = re.match(r"ppt/slides/slide(\d+)\.xml$", item.filename)
            if m:
                idx = int(m.group(1)) - 1
                xml_str = data.decode("utf-8")
                # Strip default PowerPoint rectangle drop shadows (<a:effectRef idx="2"> -> idx="0")
                xml_str = re.sub(r'<a:effectRef idx="2">', '<a:effectRef idx="0">', xml_str)
                if idx < len(plans):
                    plan = plans[idx]
                    trans_xml = TRANSITIONS.get(plan.transition, TRANSITIONS["fade"])
                    timing_xml = build_timing_xml(plan)
                else:
                    trans_xml = TRANSITIONS["fade"]
                    timing_xml = ""
                xml_str = xml_str.replace("</p:sld>", f"{trans_xml}{timing_xml}</p:sld>", 1)
                ET.fromstring(xml_str)
                data = xml_str.encode("utf-8")
            zout.writestr(item, data)
    shutil.move(tmp_path, pptx_path)
