"""Restore the microphone when OBS starts.

Windows updates often point Mic/Aux at a different device, or drop the
recording level to 0. This puts Mic/Aux back on the fifine SC3, then
restores the Windows input volume (fifine 81%, Voicemod 100%) and the
microphone device's own level (fifine about 71%, Voicemod at full).
A reading within 2% of the Windows level, or 0.2 dB of the device level,
is left as it is. The OBS Mic/Aux fader is left alone.
"""

import ctypes
import sys
import uuid
from ctypes import POINTER, Structure, byref, c_float, c_void_p

FIFINE_LEVEL = 206 / 255
VOICEMOD_LEVEL = 1.0
TOLERANCE = 0.02

# Match the name Windows shows. The endpoint id changes after an update, so it is not an identity.
TARGETS = (
    {"label": "fifine SC3", "level": FIFINE_LEVEL, "device_db": 11.34375},
    {"label": "Voicemod", "level": VOICEMOD_LEVEL, "device_db": 0.0},
)
DEVICE_TOLERANCE_DB = 0.2

S_OK = 0
S_FALSE = 1
CLSCTX_ALL = 23
DEVICE_STATE_ACTIVE = 1
E_CAPTURE = 1
STGM_READ = 0
RPC_E_CHANGED_MODE = 0x80010106


class GUID(Structure):
    _fields_ = [
        ("Data1", ctypes.c_ulong),
        ("Data2", ctypes.c_ushort),
        ("Data3", ctypes.c_ushort),
        ("Data4", ctypes.c_ubyte * 8),
    ]


class PROPERTYKEY(Structure):
    _fields_ = [("fmtid", GUID), ("pid", ctypes.c_ulong)]


class PROPVARIANT(Structure):
    _fields_ = [
        ("vt", ctypes.c_ushort),
        ("reserved1", ctypes.c_ushort),
        ("reserved2", ctypes.c_ushort),
        ("reserved3", ctypes.c_ushort),
        ("value", c_void_p),
        ("extra", c_void_p),
    ]


def _guid(text):
    parsed = uuid.UUID(text)
    raw = parsed.bytes
    value = GUID()
    value.Data1 = int.from_bytes(raw[0:4], "big")
    value.Data2 = int.from_bytes(raw[4:6], "big")
    value.Data3 = int.from_bytes(raw[6:8], "big")
    for index, byte in enumerate(raw[8:]):
        value.Data4[index] = byte
    return value


CLSID_MMDeviceEnumerator = _guid("BCDE0395-E52F-467C-8E3D-C4579291692E")
IID_IMMDeviceEnumerator = _guid("A95664D2-9614-4F35-A746-DE8DB63617E6")
IID_IAudioEndpointVolume = _guid("5CDF2C82-841E-4546-9722-0CF74078229A")
IID_IDeviceTopology = _guid("2A07407E-6497-4A18-9787-32F79BD0D98F")
IID_IPart = _guid("AE2DE0E4-5BCA-4F2D-AA46-5D13F8FDB3A9")
IID_IAudioVolumeLevel = _guid("7FB7B48F-531D-44A2-BCB3-5AD5A134B3DC")
PKEY_NAME = PROPERTYKEY(_guid("a45c254e-df1c-4efd-8020-67d146a850e0"), 14)


def _com_call(obj, index, restype, argtypes, args):
    table = ctypes.cast(obj, POINTER(POINTER(c_void_p))).contents
    prototype = ctypes.WINFUNCTYPE(restype, c_void_p, *argtypes)
    function = prototype(table[index])
    return function(obj, *args)


def _check(result, label):
    if result != S_OK:
        raise OSError("%s failed: 0x%08x" % (label, result & 0xFFFFFFFF))


def _release(obj):
    if obj:
        _com_call(obj, 2, ctypes.c_ulong, [], [])


def _percent(level):
    return "%d%%" % int(round(level * 100))


def _match(endpoint):
    name = (endpoint.get("name") or "").casefold()
    for target in TARGETS:
        if target["label"].casefold() in name:
            return target
    return None


def fifine_capture_id(endpoints=None):
    """The current Windows id for the device named fifine SC3.

    Returns None when that name is not connected. A stored id is never used,
    because Windows replaces it on update.
    """
    if endpoints is None:
        endpoints = read_endpoints()
    for endpoint in endpoints:
        if "fifine sc3" in (endpoint.get("name") or "").casefold():
            return endpoint.get("id") or None
    return None


def pick_device_volume(names, parents, volume_ids):
    """The mic device level is the volume control upstream of Capture.

    A device with a single volume control, and no Capture part, uses that control.
    """
    for part_id, name in names.items():
        if (name or "").casefold() != "capture":
            continue
        node = parents.get(part_id)
        seen = set()
        while node is not None and node not in seen:
            seen.add(node)
            if node in volume_ids:
                return node
            node = parents.get(node)
    if len(volume_ids) == 1:
        return next(iter(volume_ids))
    return None


def plan(endpoints):
    """Decide which mics to correct. Returns (actions, notes).

    notes are (severity, message). actions are writes: endpoint id, level or None, unmute.
    """
    actions = []
    notes = []
    seen = set()
    for endpoint in endpoints:
        target = _match(endpoint)
        if target is None:
            continue
        seen.add(target["label"])
        level = float(endpoint.get("level") or 0.0)
        muted = bool(endpoint.get("muted"))
        off = abs(level - target["level"]) > TOLERANCE
        label = target["label"]
        if not muted and not off:
            notes.append(("info", "Microphone %s is already at %s." % (label, _percent(target["level"]))))
            continue
        action = {"id": endpoint["id"], "level": target["level"] if off else None, "unmute": muted}
        actions.append(action)
        parts = []
        if off:
            parts.append("was at %s" % _percent(level))
        if muted:
            parts.append("was muted")
        done = []
        if off:
            done.append("set it to %s" % _percent(target["level"]))
        if muted:
            done.append("unmuted it")
        notes.append(("warning", "Microphone %s %s. %s." % (label, " and ".join(parts), _sentence(done))))
    for target in TARGETS:
        if target["label"] not in seen:
            notes.append(("warning", "Microphone %s is not connected." % target["label"]))
    return actions, notes


def _sentence(parts):
    if len(parts) == 1:
        text = parts[0]
    else:
        text = " and ".join(parts)
    return text[:1].upper() + text[1:]


def _enumerator():
    ole32 = ctypes.windll.ole32
    if not getattr(_enumerator, "ready", False):
        ole32.CoInitialize.argtypes = [c_void_p]
        ole32.CoInitialize.restype = ctypes.c_long
        ole32.CoCreateInstance.argtypes = [c_void_p, c_void_p, ctypes.c_ulong, c_void_p, POINTER(c_void_p)]
        ole32.CoCreateInstance.restype = ctypes.c_long
        ole32.CoTaskMemFree.argtypes = [c_void_p]
        ole32.CoTaskMemFree.restype = None
        _enumerator.ready = True
    started = ole32.CoInitialize(None)
    if started not in (S_OK, S_FALSE) and (started & 0xFFFFFFFF) != RPC_E_CHANGED_MODE:
        _check(started, "CoInitialize")
    enumerator = c_void_p()
    _check(
        ole32.CoCreateInstance(
            byref(CLSID_MMDeviceEnumerator), None, CLSCTX_ALL, byref(IID_IMMDeviceEnumerator), byref(enumerator)
        ),
        "CoCreateInstance",
    )
    return ole32, enumerator


def _endpoint_volume(device):
    volume = c_void_p()
    _check(
        _com_call(
            device,
            3,
            ctypes.c_long,
            [POINTER(GUID), ctypes.c_ulong, c_void_p, POINTER(c_void_p)],
            [byref(IID_IAudioEndpointVolume), CLSCTX_ALL, None, byref(volume)],
        ),
        "Activate",
    )
    return volume


def _read_name(ole32, device):
    store = c_void_p()
    try:
        _check(
            _com_call(device, 4, ctypes.c_long, [ctypes.c_ulong, POINTER(c_void_p)], [STGM_READ, byref(store)]),
            "OpenPropertyStore",
        )
        variant = PROPVARIANT()
        key = PKEY_NAME
        _check(
            _com_call(
                store,
                5,
                ctypes.c_long,
                [POINTER(PROPERTYKEY), POINTER(PROPVARIANT)],
                [byref(key), byref(variant)],
            ),
            "GetValue",
        )
        name = ctypes.wstring_at(variant.value) if variant.value else ""
        if variant.value:
            ole32.CoTaskMemFree(variant.value)
        return name
    finally:
        _release(store)


def read_endpoints():
    if sys.platform != "win32":
        return []
    ole32, enumerator = _enumerator()
    collection = c_void_p()
    endpoints = []
    try:
        _check(
            _com_call(
                enumerator,
                3,
                ctypes.c_long,
                [ctypes.c_int, ctypes.c_ulong, POINTER(c_void_p)],
                [E_CAPTURE, DEVICE_STATE_ACTIVE, byref(collection)],
            ),
            "EnumAudioEndpoints",
        )
        count = ctypes.c_uint()
        _check(_com_call(collection, 3, ctypes.c_long, [POINTER(ctypes.c_uint)], [byref(count)]), "GetCount")
        for index in range(count.value):
            device = c_void_p()
            volume = c_void_p()
            endpoint_id = ctypes.c_wchar_p()
            try:
                _check(
                    _com_call(collection, 4, ctypes.c_long, [ctypes.c_uint, POINTER(c_void_p)], [index, byref(device)]),
                    "Item",
                )
                _check(_com_call(device, 5, ctypes.c_long, [POINTER(ctypes.c_wchar_p)], [byref(endpoint_id)]), "GetId")
                name = _read_name(ole32, device)
                volume = _endpoint_volume(device)
                level = c_float()
                muted = ctypes.c_int()
                _check(_com_call(volume, 9, ctypes.c_long, [POINTER(c_float)], [byref(level)]), "GetMasterVolumeLevelScalar")
                _check(_com_call(volume, 15, ctypes.c_long, [POINTER(ctypes.c_int)], [byref(muted)]), "GetMute")
                endpoints.append({
                    "name": name,
                    "id": endpoint_id.value or "",
                    "level": level.value,
                    "muted": bool(muted.value),
                })
            finally:
                if endpoint_id:
                    ole32.CoTaskMemFree(endpoint_id)
                _release(volume)
                _release(device)
    finally:
        _release(collection)
        _release(enumerator)
    return endpoints


def _device_by_id(enumerator, endpoint_id):
    device = c_void_p()
    _check(
        _com_call(
            enumerator,
            5,
            ctypes.c_long,
            [ctypes.c_wchar_p, POINTER(c_void_p)],
            [endpoint_id, byref(device)],
        ),
        "GetDevice",
    )
    return device


def apply_actions(actions):
    if not actions or sys.platform != "win32":
        return
    ole32, enumerator = _enumerator()
    try:
        for action in actions:
            device = c_void_p()
            volume = c_void_p()
            try:
                device = _device_by_id(enumerator, action["id"])
                volume = _endpoint_volume(device)
                if action.get("level") is not None:
                    _check(
                        _com_call(volume, 7, ctypes.c_long, [c_float, c_void_p], [float(action["level"]), None]),
                        "SetMasterVolumeLevelScalar",
                    )
                if action.get("unmute"):
                    result = _com_call(volume, 14, ctypes.c_long, [ctypes.c_int, c_void_p], [0, None])
                    if result not in (S_OK, S_FALSE):
                        _check(result, "SetMute")
            finally:
                _release(volume)
                _release(device)
    finally:
        _release(enumerator)


def _part_name(ole32, part):
    name = ctypes.c_wchar_p()
    result = _com_call(part, 3, ctypes.c_long, [POINTER(ctypes.c_wchar_p)], [byref(name)])
    if result != S_OK or not name:
        return ""
    text = name.value or ""
    ole32.CoTaskMemFree(name)
    return text


def _volume_info(part):
    volume = c_void_p()
    result = _com_call(
        part,
        13,
        ctypes.c_long,
        [ctypes.c_ulong, POINTER(GUID), POINTER(c_void_p)],
        [CLSCTX_ALL, byref(IID_IAudioVolumeLevel), byref(volume)],
    )
    if result != S_OK:
        return None
    try:
        count = ctypes.c_uint()
        _check(_com_call(volume, 3, ctypes.c_long, [POINTER(ctypes.c_uint)], [byref(count)]), "GetChannelCount")
        levels = []
        low = c_float()
        high = c_float()
        step = c_float()
        for channel in range(count.value):
            level = c_float()
            _check(
                _com_call(
                    volume,
                    4,
                    ctypes.c_long,
                    [ctypes.c_uint, POINTER(c_float), POINTER(c_float), POINTER(c_float)],
                    [channel, byref(low), byref(high), byref(step)],
                ),
                "GetLevelRange",
            )
            _check(_com_call(volume, 5, ctypes.c_long, [ctypes.c_uint, POINTER(c_float)], [channel, byref(level)]), "GetLevel")
            levels.append(level.value)
        return {"levels": levels, "low": low.value, "high": high.value}
    finally:
        _release(volume)


def _walk_parts(ole32, parts, parent_id, names, parents, volumes, seen):
    count = ctypes.c_uint()
    if _com_call(parts, 3, ctypes.c_long, [POINTER(ctypes.c_uint)], [byref(count)]) != S_OK:
        return
    for index in range(count.value):
        part = c_void_p()
        if _com_call(parts, 4, ctypes.c_long, [ctypes.c_uint, POINTER(c_void_p)], [index, byref(part)]) != S_OK:
            continue
        try:
            local_id = ctypes.c_uint()
            if _com_call(part, 4, ctypes.c_long, [POINTER(ctypes.c_uint)], [byref(local_id)]) != S_OK:
                continue
            key = int(local_id.value)
            if key in seen:
                continue
            seen.add(key)
            names[key] = _part_name(ole32, part)
            parents[key] = parent_id
            info = _volume_info(part)
            if info is not None:
                volumes[key] = info
            if len(seen) > 80:
                continue
            for direction in (10, 11):
                nxt = c_void_p()
                if _com_call(part, direction, ctypes.c_long, [POINTER(c_void_p)], [byref(nxt)]) != S_OK or not nxt:
                    continue
                try:
                    _walk_parts(ole32, nxt, key, names, parents, volumes, seen)
                finally:
                    _release(nxt)
        finally:
            _release(part)


def _open_topology(device):
    topology = c_void_p()
    connector = c_void_p()
    connected = c_void_p()
    part = c_void_p()
    _check(
        _com_call(
            device,
            3,
            ctypes.c_long,
            [POINTER(GUID), ctypes.c_ulong, c_void_p, POINTER(c_void_p)],
            [byref(IID_IDeviceTopology), CLSCTX_ALL, None, byref(topology)],
        ),
        "Activate topology",
    )
    try:
        _check(_com_call(topology, 4, ctypes.c_long, [ctypes.c_uint, POINTER(c_void_p)], [0, byref(connector)]), "GetConnector")
        _check(_com_call(connector, 8, ctypes.c_long, [POINTER(c_void_p)], [byref(connected)]), "GetConnectedTo")
        _check(_com_call(connected, 0, ctypes.c_long, [POINTER(GUID), POINTER(c_void_p)], [byref(IID_IPart), byref(part)]), "QueryInterface")
    except Exception:
        _release(part)
        _release(connected)
        _release(connector)
        _release(topology)
        raise
    return topology, connector, connected, part


def _map_device(endpoint_id):
    ole32, enumerator = _enumerator()
    device = topology = connector = connected = part = c_void_p()
    names, parents, volumes = {}, {}, {}
    try:
        device = _device_by_id(enumerator, endpoint_id)
        topology, connector, connected, part = _open_topology(device)
        start_id = ctypes.c_uint()
        _com_call(part, 4, ctypes.c_long, [POINTER(ctypes.c_uint)], [byref(start_id)])
        names[int(start_id.value)] = _part_name(ole32, part)
        for direction in (10, 11):
            nxt = c_void_p()
            if _com_call(part, direction, ctypes.c_long, [POINTER(c_void_p)], [byref(nxt)]) != S_OK or not nxt:
                continue
            try:
                _walk_parts(ole32, nxt, int(start_id.value), names, parents, volumes, set(names))
            finally:
                _release(nxt)
        return names, parents, volumes
    finally:
        for obj in (part, connected, connector, topology, device, enumerator):
            _release(obj)


def _device_percent(level, low, high):
    span = high - low
    if span <= 0:
        return 0
    return int(round((level - low) / span * 100))


def _set_device_db(endpoint_id, part_id, db):
    """Set one device volume. The topology is left open on purpose.

    Releasing the topology after SetLevel crashes this fifine driver.
    The device and topology pointers are dropped instead of released.
    """
    ole32, enumerator = _enumerator()
    device = topology = connector = connected = part = c_void_p()
    state = {"wrote": False}
    try:
        device = _device_by_id(enumerator, endpoint_id)
        topology, connector, connected, part = _open_topology(device)
        found = {}

        def visit(parts):
            count = ctypes.c_uint()
            if _com_call(parts, 3, ctypes.c_long, [POINTER(ctypes.c_uint)], [byref(count)]) != S_OK:
                return
            for index in range(count.value):
                item = c_void_p()
                if _com_call(parts, 4, ctypes.c_long, [ctypes.c_uint, POINTER(c_void_p)], [index, byref(item)]) != S_OK:
                    continue
                try:
                    local_id = ctypes.c_uint()
                    if _com_call(item, 4, ctypes.c_long, [POINTER(ctypes.c_uint)], [byref(local_id)]) != S_OK:
                        continue
                    key = int(local_id.value)
                    if key in found:
                        continue
                    found[key] = True
                    if key == part_id:
                        volume = c_void_p()
                        _check(
                            _com_call(
                                item,
                                13,
                                ctypes.c_long,
                                [ctypes.c_ulong, POINTER(GUID), POINTER(c_void_p)],
                                [CLSCTX_ALL, byref(IID_IAudioVolumeLevel), byref(volume)],
                            ),
                            "Activate volume",
                        )
                        try:
                            count_channels = ctypes.c_uint()
                            _check(_com_call(volume, 3, ctypes.c_long, [POINTER(ctypes.c_uint)], [byref(count_channels)]), "GetChannelCount")
                            state["wrote"] = True
                            for channel in range(count_channels.value):
                                _check(
                                    _com_call(volume, 6, ctypes.c_long, [ctypes.c_uint, c_float, c_void_p], [channel, float(db), None]),
                                    "SetLevel",
                                )
                        finally:
                            _release(volume)
                        return
                    for direction in (10, 11):
                        nxt = c_void_p()
                        if _com_call(item, direction, ctypes.c_long, [POINTER(c_void_p)], [byref(nxt)]) != S_OK or not nxt:
                            continue
                        try:
                            visit(nxt)
                        finally:
                            _release(nxt)
                finally:
                    _release(item)

        for direction in (10, 11):
            nxt = c_void_p()
            if _com_call(part, direction, ctypes.c_long, [POINTER(c_void_p)], [byref(nxt)]) != S_OK or not nxt:
                continue
            try:
                visit(nxt)
            finally:
                _release(nxt)
    finally:
        _release(part)
        _release(connected)
        _release(connector)
        _release(enumerator)
        if not state["wrote"]:
            _release(topology)
            _release(device)


def correct_devices(endpoints):
    """Restore the microphone device level, which is separate from the Windows slider."""
    notes = []
    for endpoint in endpoints:
        target = _match(endpoint)
        if target is None or "device_db" not in target:
            continue
        label = target["label"]
        try:
            names, parents, volumes = _map_device(endpoint["id"])
        except (OSError, Exception):
            notes.append(("warning", "Microphone %s device level could not be read." % label))
            continue
        chosen = pick_device_volume(names, parents, set(volumes))
        info = volumes.get(chosen) if chosen is not None else None
        if not info or not info["levels"]:
            notes.append(("warning", "Microphone %s device level could not be read." % label))
            continue
        current = info["levels"][0]
        goal = float(target["device_db"])
        goal_percent = _device_percent(goal, info["low"], info["high"])
        if all(abs(level - goal) <= DEVICE_TOLERANCE_DB for level in info["levels"]):
            notes.append(("info", "Microphone %s device level is already at %d%%." % (label, goal_percent)))
            continue
        was = _device_percent(current, info["low"], info["high"])
        try:
            _set_device_db(endpoint["id"], chosen, goal)
        except (OSError, Exception):
            notes.append(("warning", "Microphone %s device level was at %d%% and could not be changed." % (label, was)))
            continue
        notes.append(("warning", "Microphone %s device level was at %d%%. Set it to %d%%." % (label, was, goal_percent)))
    return notes


def ensure():
    """Read the Windows mics and correct them. Returns (severity, message) pairs."""
    if sys.platform != "win32":
        return [("info", "Microphone check skipped: this is not Windows.")]
    endpoints = read_endpoints()
    actions, notes = plan(endpoints)
    apply_actions(actions)
    notes.extend(correct_devices(endpoints))
    return notes


def _self_check():
    zero = [{"name": "Microphone (fifine SC3)", "id": "{old}", "level": 0.0, "muted": True}]
    actions, notes = plan(zero)
    assert len(actions) == 1 and actions[0]["unmute"] and actions[0]["level"] == FIFINE_LEVEL
    assert notes[0][0] == "warning" and "0%" in notes[0][1] and "81%" in notes[0][1]
    assert any("Voicemod" in note[1] and "not connected" in note[1] for note in notes)

    fine = [
        {"name": "Microphone (fifine SC3)", "id": "{old}", "level": FIFINE_LEVEL, "muted": False},
        {"name": "Microphone (Voicemod Virtual Audio Device (WDM))", "id": "{voice}", "level": 0.999999, "muted": False},
    ]
    actions, notes = plan(fine)
    assert actions == []
    assert all(note[0] == "info" for note in notes)

    renamed = [{"name": "Microphone (fifine SC3)", "id": "{0.0.1.00000000}.{aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee}", "level": 0.1, "muted": False}]
    actions, notes = plan(renamed)
    assert actions[0]["id"] == renamed[0]["id"]
    assert actions[0]["level"] == FIFINE_LEVEL
    stale = [{"name": "Microphone (Realtek(R) Audio)", "id": "{old}", "level": VOICEMOD_LEVEL, "muted": True}]
    actions, notes = plan(stale)
    assert actions == []
    assert any("fifine" in note[1] and "not connected" in note[1] for note in notes)

    names = {1: "Capture", 2: "Mux", 3: "Volume", 4: "Volume", 5: "DAC"}
    parents = {1: 2, 2: 3, 5: 4}
    assert pick_device_volume(names, parents, {3, 4}) == 3
    assert pick_device_volume({7: "Mic Volume"}, {}, {7}) == 7
    assert fifine_capture_id([{"name": "Other", "id": "{old}"}]) is None
    assert fifine_capture_id([{"name": "Microphone (fifine SC3)", "id": "{new}"}]) == "{new}"
    assert fifine_capture_id([]) is None


if __name__ == "__main__":
    _self_check()
    for severity, message in ensure():
        print("%s: %s" % (severity, message))
